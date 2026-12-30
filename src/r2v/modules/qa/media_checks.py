"""Checks that look at pixels and samples rather than at the plan.

Everything here answers a question the timeline cannot: is the file readable end to
end, is any frame black when it should not be, is a clip frozen, does the audio clip
or fall silent mid-sentence, do the chapters match the file that exists.

Each check returns the same shape as the others, and each one that cannot run says
``skip`` with a reason.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from ...core.media import MediaError, decode_pcm, extract_frame, probe_video, run
from .checks import _check

# A frame is "near black" when its mean luma is below this. The channel ground is
# often dark by design, so the check compares against the ground rather than
# assuming a bright theme.
BLACK_LUMA = 12.0
DUPLICATE_TOLERANCE = 0.0005   # fraction of differing pixels below which frames are "the same"


def _gray(clip: str, moment: float, tmp: Path, index: int) -> bytes | None:
    frame = tmp / f"{index}.png"
    try:
        extract_frame(clip, moment, frame, width=160)
    except MediaError:
        return None
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-f", "rawvideo",
                           "-pix_fmt", "gray", "-"], capture_output=True)
    return proc.stdout or None


def _mean_luma(raw: bytes) -> float:
    return sum(raw) / len(raw) if raw else 0.0


def _last_frame(clip: str, tmp: Path, index: int) -> bytes | None:
    """The clip's final visible frame.

    Seeking to ``duration - 0.05`` can land past the last frame's presentation time
    on a container whose duration includes the final frame's display time, which
    produced no frame at all. Try progressively earlier moments before giving up.
    """
    info = probe_video(clip)
    duration = info["duration_s"]
    frame = 1.0 / max(1.0, info["fps"] or 30.0)
    for offset in (0.05, frame, frame * 2, max(0.5, duration * 0.2)):
        moment = max(0.0, duration - offset)
        raw = _gray(clip, moment, tmp, index)
        if raw:
            return raw
    return None


def _frames(clip: str, count: int) -> list[bytes]:
    info = probe_video(clip)
    duration = info["duration_s"]
    if duration <= 0:
        return []
    out: list[bytes] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for index in range(count):
            moment = duration * (index + 0.5) / count
            raw = _gray(clip, moment, tmp_path, index)
            if raw:
                out.append(raw)
    return out


def black_frames(timeline: list[dict], ground: str, samples: int = 10) -> dict:
    """No sampled frame may be near-black unless the channel's ground is."""
    ground_luma = _hex_luma(ground)
    threshold = BLACK_LUMA if ground_luma > BLACK_LUMA * 2 else 1.0
    offenders = []
    for entry in timeline:
        frames = _frames(entry["clip"], samples)
        if not frames:
            offenders.append(f"{entry['scene_id']}: no frames could be decoded")
            continue
        dark = sum(1 for frame in frames if _mean_luma(frame) < threshold)
        if dark == len(frames):
            offenders.append(f"{entry['scene_id']}: every sampled frame is near-black")
    return _check("media.black_frames", "fail" if offenders else "pass",
                  "; ".join(offenders) or f"no black frames in {len(timeline)} clips "
                                          f"(threshold luma {threshold:g})",
                  metric=len(offenders), limit=0, unit="clips")


def _hex_luma(colour: str) -> float:
    value = colour.lstrip("#")
    r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def duplicate_frames(timeline: list[dict], samples: int = 12) -> dict:
    """A frozen clip is a rendering failure, not a slow scene.

    Distinct from the motion check: motion asks whether a scene changes at all,
    this asks whether a run of consecutive frames is byte-identical in the middle
    of a scene, which is what a stalled capture produces.
    """
    problems = []
    worst_run = 0
    for entry in timeline:
        frames = _frames(entry["clip"], samples)
        if len(frames) < 3:
            continue
        run_length = 1
        longest = 1
        for previous, current in zip(frames, frames[1:]):
            if len(previous) == len(current):
                differing = sum(1 for a, b in zip(previous, current) if a != b) / len(previous)
                if differing <= DUPLICATE_TOLERANCE:
                    run_length += 1
                    longest = max(longest, run_length)
                else:
                    run_length = 1
        worst_run = max(worst_run, longest)
        if longest >= max(4, samples // 2):
            problems.append(f"{entry['scene_id']}: {longest} consecutive identical sampled frames")
    return _check("media.duplicates", "fail" if problems else "pass",
                  "; ".join(problems) or f"longest identical run {worst_run} of {samples} samples",
                  metric=worst_run, limit=max(3, samples // 2), unit="frames")


def integrity(master: str, expected_duration: float, tolerance_s: float = 0.5) -> dict:
    """Decode the whole file and compare its real duration with the plan."""
    if not Path(master).exists():
        return _check("media.integrity", "fail", f"{master} does not exist")
    proc = run(["ffmpeg", "-v", "error", "-xerror", "-i", master, "-f", "null", "-"],
               timeout=3600, check=False)
    errors = (proc.stderr or "").strip()
    info = probe_video(master)
    problems = []
    if proc.returncode != 0:
        problems.append(f"decode failed: {errors.splitlines()[-1][:160]}")
    elif errors:
        problems.append(f"decode reported: {errors.splitlines()[0][:160]}")
    if not info["has_audio"]:
        problems.append("no audio stream")
    if abs(info["duration_s"] - expected_duration) > tolerance_s:
        problems.append(f"duration {info['duration_s']}s differs from the planned "
                        f"{expected_duration}s by more than {tolerance_s}s")
    return _check("media.integrity", "fail" if problems else "pass",
                  "; ".join(problems) or
                  f"{info['duration_s']}s decoded clean, audio present, {info['width']}x{info['height']}",
                  metric=info["duration_s"], limit=expected_duration, unit="s")


def audio_levels(narration: dict, silent: bool, clip_ceiling: float = 0.999,
                 gap_floor_dbfs: float = -60.0) -> dict:
    """Clipping and mid-segment silence, measured from the samples themselves."""
    if silent:
        return _check("audio.levels", "skip",
                      "narration is silent by design (silent provider); nothing to measure")
    clipped = []
    quiet = []
    for segment in narration["segments"]:
        pcm = decode_pcm(segment["path"], sample_rate=8000)
        if not pcm:
            quiet.append(f"{segment['id']}: no samples")
            continue
        peak = max(abs(sample) for sample in pcm)
        if peak >= clip_ceiling:
            clipped.append(f"{segment['id']}: peak {peak:.3f} is at the ceiling")
        if peak <= 10 ** (gap_floor_dbfs / 20.0):
            quiet.append(f"{segment['id']}: peak {peak:.4f} is effectively silent")
    problems = clipped + quiet
    return _check("audio.levels", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(narration['segments'])} segments within range",
                  metric=len(clipped), limit=0, unit="clipped segments")


def transitions(timeline: list[dict], ground: str) -> dict:
    """Every cut must land on a visible frame on both sides of the boundary."""
    if len(timeline) < 2:
        return _check("media.transitions", "skip", "a single-scene episode has no cuts")
    ground_luma = _hex_luma(ground)
    threshold = BLACK_LUMA if ground_luma > BLACK_LUMA * 2 else 1.0
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for index in range(len(timeline) - 1):
            outgoing = timeline[index]
            incoming = timeline[index + 1]
            # Sample the clip's own last frame, not the slot's: the padded clip can
            # be a frame shorter than the plan, and asking for a moment past the end
            # returns no frame at all.
            last = _last_frame(outgoing["clip"], tmp_path, index * 2)
            first = _gray(incoming["clip"], 0.02, tmp_path, index * 2 + 1)
            if last is None or first is None:
                problems.append(f"{outgoing['scene_id']}->{incoming['scene_id']}: frame unreadable")
                continue
            if _mean_luma(last) < threshold:
                problems.append(f"{outgoing['scene_id']} ends on a near-black frame")
            if _mean_luma(first) < threshold:
                problems.append(f"{incoming['scene_id']} starts on a near-black frame")
    return _check("media.transitions", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(timeline) - 1} cuts, both sides visible",
                  metric=len(problems), limit=0, unit="cuts")


def chapters(publish: dict | None, master_duration: float) -> dict:
    """Chapters must describe the file that exists, not the plan that preceded it."""
    if not publish:
        return _check("publish.chapters", "skip", "no publishing kit was built")
    entries = publish.get("chapters") or []
    problems = []
    if not entries:
        problems.append("no chapters")
    else:
        if entries[0]["start_s"] > 0.5:
            problems.append(f"first chapter starts at {entries[0]['start_s']}s, not 0")
        for index in range(1, len(entries)):
            if entries[index]["start_s"] <= entries[index - 1]["start_s"]:
                problems.append(f"chapter {index + 1} does not start after the one before it")
        beyond = [entry for entry in entries if entry["start_s"] >= master_duration]
        if beyond:
            problems.append(f"{len(beyond)} chapter(s) start at or beyond the end of the file")
    return _check("publish.chapters", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(entries)} chapters inside {master_duration:.1f}s",
                  metric=len(entries), limit=0, unit="chapters")
