"""ffmpeg and ffprobe, wrapped so the rest of the code never builds a filter graph.

Everything that touches media goes through here. Two reasons: a single place to
report the command that failed, and a single place to keep the ffmpeg flags that
were learned the hard way (see ``pad_video_to`` for one).
"""
from __future__ import annotations

import array
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Sequence

from .errors import MediaError

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
FFPROBE = shutil.which("ffprobe") or "ffprobe"


def have_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def require_ffmpeg() -> None:
    if not have_ffmpeg():
        raise MediaError(
            "ffmpeg and ffprobe are required for anything that touches media. "
            "Install ffmpeg, or run only the stages that produce JSON artifacts."
        )


def run(cmd: Sequence[str], timeout: int = 900, check: bool = True,
        cwd: str | Path | None = None) -> subprocess.CompletedProcess:
    """Run a command and raise MediaError with its output if it fails.

    ``cwd`` is here because engines are addressed by their own checkout: three
    adapters were written passing it before the signature supported it, which only
    surfaced the first time one of them was actually run.
    """
    try:
        proc = subprocess.run(list(map(str, cmd)), capture_output=True, text=True,
                              timeout=timeout, cwd=str(cwd) if cwd else None)
    except FileNotFoundError as exc:
        raise MediaError(f"{cmd[0]}: not found on PATH") from exc
    except subprocess.TimeoutExpired as exc:
        raise MediaError(f"{cmd[0]} timed out after {timeout}s") from exc
    if check and proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-12:]
        raise MediaError(
            f"{' '.join(map(str, cmd[:6]))}… failed (exit {proc.returncode}):\n" + "\n".join(tail)
        )
    return proc


# -- video -----------------------------------------------------------------
def probe_video(path: str | Path) -> dict:
    """Duration, size, fps, pixel format, and whether there is an audio stream."""
    out = run([FFPROBE, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]).stdout
    data = json.loads(out or "{}")
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if video is None:
        raise MediaError(f"{path}: no video stream")
    num, _, den = (video.get("r_frame_rate") or "0/1").partition("/")
    fps = float(num) / float(den or 1) if float(den or 1) else 0.0
    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0.0)
    return {
        "path": str(path),
        "duration_s": round(duration, 3),
        "width": int(video.get("width", 0)),
        "height": int(video.get("height", 0)),
        "fps": round(fps, 3),
        "pix_fmt": video.get("pix_fmt", ""),
        "has_audio": audio is not None,
        "frames": int(video.get("nb_frames") or 0) or None,
        "codec": video.get("codec_name", ""),
    }


def has_alpha(path: str | Path) -> bool:
    return "a" in probe_video(path)["pix_fmt"].lower()


def frame_count(path: str | Path) -> int:
    """Count decoded frames. Slower than trusting nb_frames, and right."""
    out = run([FFPROBE, "-v", "error", "-select_streams", "v:0", "-count_frames",
               "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", str(path)]).stdout
    return int((out or "0").strip() or 0)


def extract_frame(path: str | Path, seconds: float, out_png: str | Path, width: int = 480) -> Path:
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-v", "error", "-y", "-ss", f"{max(0.0, seconds):.3f}", "-i", str(path),
         "-frames:v", "1", "-vf", f"scale={width}:-2", str(out_png)])
    return out_png


def encode_png_sequence(pattern: str | Path, out_path: str | Path, fps: int,
                        crf: int = 18, preset: str = "veryfast", pix_fmt: str = "yuv420p") -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-v", "error", "-y", "-framerate", str(fps), "-i", str(pattern),
         "-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", pix_fmt, str(out_path)])
    return out_path


def normalise_clip(src: str | Path, dst: str | Path, width: int, height: int, fps: int,
                   ground: str, crf: int = 18, preset: str = "veryfast") -> dict:
    """Fit one clip into the channel frame and paint the channel ground under it.

    Two paths, and which one ran is recorded rather than assumed:

    * alpha: the clip is overlaid on a solid ground, so the ground is exact.
    * no alpha: the engine painted its own background. It is fitted and scaled,
      and the caller must check the result (see ``modules.qa.background``); this
      function never claims the background is controlled when it is not.
    """
    src, dst = Path(src), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    hexcol = "0x" + ground.lstrip("#")
    if has_alpha(src):
        run([FFMPEG, "-v", "error", "-y",
             "-f", "lavfi", "-i", f"color=c={hexcol}:s={width}x{height}:r={fps}",
             "-i", str(src),
             "-filter_complex",
             f"[1:v]scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,"
             f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black@0[fg];"
             "[0:v][fg]overlay=shortest=1,format=yuv444p",
             "-pix_fmt", "yuv444p", "-colorspace", "bt709",
             "-color_primaries", "bt709", "-color_trc", "bt709",
             "-c:v", "libx264", "-preset", preset, "-crf", str(crf), str(dst)])
        return {"method": "alpha overlay onto channel ground", "background_controlled": True}
    run([FFMPEG, "-v", "error", "-y", "-i", str(src),
         "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease:flags=lanczos,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color={hexcol},format=yuv420p",
         "-r", str(fps), "-c:v", "libx264", "-preset", preset, "-crf", str(crf), str(dst)])
    return {"method": "re-encoded, engine-painted background", "background_controlled": False}


def concat_clips(clips: Sequence[str | Path], out_path: str | Path) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    listing = out_path.parent / f".{out_path.stem}-concat.txt"
    listing.write_text("".join(f"file '{Path(c).resolve()}'\n" for c in clips))
    try:
        run([FFMPEG, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
             "-c", "copy", str(out_path)])
    finally:
        listing.unlink(missing_ok=True)
    return out_path


def pad_video_to(src: str | Path, dst: str | Path, seconds: float, fps: int,
                 crf: int = 18, preset: str = "veryfast", pix_fmt: str = "yuv420p") -> Path:
    """Hold the last frame until the clip is at least ``seconds`` long.

    ``tpad=stop_mode=clone`` is the only way to extend a clip without motion
    artefacts, and it is applied *before* the audio mux so ``-shortest`` cuts on
    the narration rather than on the padded video.
    """
    import math

    info = probe_video(src)
    # Pad exactly to the target and only when the clip is short. Adding a fixed
    # safety margin per scene accumulated a 40 ms-per-scene drift that the sync
    # check then reported, correctly, as a failure.
    pad = max(0.0, seconds - info["duration_s"])
    if pad > 0:
        pad = math.ceil(pad * fps - 1e-6) / fps  # land on the frame grid
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if pad <= 0:
        # Copy rather than re-encode: re-encoding to the same frame rate is not a
        # no-op, it re-quantises the duration (1.5 s became 1.6 s at 10 fps).
        run([FFMPEG, "-v", "error", "-y", "-i", str(src), "-c", "copy", str(dst)])
        return dst
    run([FFMPEG, "-v", "error", "-y", "-i", str(src),
         "-filter_complex", f"[0:v]tpad=stop_mode=clone:stop_duration={pad:.3f},setpts=PTS-STARTPTS[v]",
         "-map", "[v]", "-r", str(fps), "-c:v", "libx264", "-preset", preset,
         "-crf", str(crf), "-pix_fmt", pix_fmt, str(dst)])
    return dst


# -- audio -----------------------------------------------------------------
def wav_info(path: str | Path) -> dict:
    with wave.open(str(path)) as fh:
        return {
            "sample_rate": fh.getframerate(),
            "channels": fh.getnchannels(),
            "frames": fh.getnframes(),
            "duration_s": round(fh.getnframes() / float(fh.getframerate()), 4),
        }


def wav_duration(path: str | Path) -> float:
    return wav_info(path)["duration_s"]


def write_wav(path: str | Path, samples, sample_rate: int) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = array.array("h", (max(-32767, min(32767, int(round(s * 32767)))) for s in samples))
    with wave.open(str(path), "w") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(sample_rate)
        fh.writeframes(pcm.tobytes())
    return path


def read_wav(path: str | Path) -> tuple[array.array, int]:
    with wave.open(str(path)) as fh:
        sr = fh.getframerate()
        raw = fh.readframes(fh.getnframes())
    samples = array.array("h")
    samples.frombytes(raw)
    return array.array("f", (s / 32768.0 for s in samples)), sr


def silence(seconds: float, sample_rate: int) -> array.array:
    return array.array("f", bytes(4 * int(max(0.0, seconds) * sample_rate)))


def concat_audio(parts: Sequence[array.array]) -> array.array:
    out = array.array("f")
    for part in parts:
        out.extend(part)
    return out


def decode_pcm(path: str | Path, sample_rate: int = 16000, channels: int = 1) -> array.array:
    """Decode any media file to float32 PCM in memory. Used by sync measurement."""
    proc = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-ac", str(channels),
                           "-ar", str(sample_rate), "-f", "f32le", "-"],
                          capture_output=True)
    if proc.returncode != 0:
        raise MediaError(f"decoding audio from {path} failed: {proc.stderr.decode()[-500:]}")
    out = array.array("f")
    out.frombytes(proc.stdout)
    return out


def measure_loudness(path: str | Path) -> dict:
    """Integrated loudness and true peak, via ffmpeg's loudnorm in analysis mode."""
    proc = subprocess.run([FFMPEG, "-v", "info", "-i", str(path), "-af",
                           "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True)
    text = (proc.stderr or "").strip()
    start, end = text.rfind("{"), text.rfind("}")
    if start == -1 or end == -1:
        return {"error": "loudnorm produced no report"}
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return {"error": "loudnorm report was not valid JSON"}
    return {
        "input_i": float(data.get("input_i", "nan")),
        "input_tp": float(data.get("input_tp", "nan")),
        "input_lra": float(data.get("input_lra", "nan")),
    }


def normalise_loudness(src: str | Path, dst: str | Path, target_lufs: float = -16.0) -> Path:
    src, dst = Path(src), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    run([FFMPEG, "-v", "error", "-y", "-i", str(src),
         "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(dst)])
    return dst


def mux_audio(video: str | Path, audio: str | Path, dst: str | Path,
              target_lufs: float = -16.0, normalise: bool = True) -> Path:
    """Attach narration to a video, cutting at the narration's end, not the video's.

    ``normalise=False`` is for silent narration: loudnorm requires a target above
    -70 LUFS, and asking it to normalise silence produced "Numerical result out of
    range" instead of a file.
    """
    video, audio, dst = Path(video), Path(audio), Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [FFMPEG, "-v", "error", "-y", "-i", str(video), "-i", str(audio),
           "-map", "0:v", "-map", "1:a"]
    if normalise:
        cmd += ["-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11"]
    cmd += ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-shortest", "-movflags", "+faststart", str(dst)]
    run(cmd)
    return dst


def version() -> dict:
    info = {}
    for name, cmd in (("ffmpeg", [FFMPEG, "-version"]), ("ffprobe", [FFPROBE, "-version"])):
        try:
            info[name] = run(cmd).stdout.splitlines()[0]
        except MediaError as exc:
            info[name] = f"unavailable: {exc}"
    return info


def log_to_stderr(message: str) -> None:
    print(message, file=sys.stderr)
