"""Assembly: place every clip on the narration's timeline and master the result.

The rule that took a bug to learn: video is padded to the narration, never the
other way round, and there is no ``apad`` on the audio. With an infinite audio
stream, ``-shortest`` cuts at the padded video instead of at the end of the
narration, which produced a 23-second master for 15 seconds of speech.
"""
from __future__ import annotations

from pathlib import Path

from ...core.media import (concat_audio, concat_clips, decode_pcm, measure_loudness,
                           mux_audio, pad_video_to, probe_video, write_wav)
from .subtitles import write_srt, split_cue


def build_timeline(composed: list[dict], narration: dict, config) -> list[dict]:
    """Attach each clip to its narration segment and compute start/end times."""
    segments = {segment["id"]: segment for segment in narration["segments"]}
    timeline: list[dict] = []
    cursor = 0.0
    for entry in composed:
        segment = segments.get(entry["scene_id"])
        if segment is None:
            raise ValueError(f"scene {entry['scene_id']} has no narration segment")
        duration = max(float(segment["duration_s"]), entry["duration_s"])
        timeline.append({
            **{k: v for k, v in entry.items() if k != "background_check"},
            "narration_id": entry["scene_id"],
            "duration_s": round(duration, 4),
            "start_s": round(cursor, 4),
            "end_s": round(cursor + duration, 4),
        })
        cursor += duration
    return timeline


def assemble(timeline: list[dict], narration: dict, script: dict, out_dir: str | Path,
             config, fps: int | None = None) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = fps or int(config.get("video.fps", 30))
    target_lufs = float(config.get("audio.target_lufs", -16))
    crf = int(config.get("video.crf", 18))
    preset = str(config.get("video.preset", "veryfast"))
    sample_rate = int(narration.get("sample_rate", config.get("audio.sample_rate", 24000)))

    padded: list[Path] = []
    # Re-derive each slot from the clip that padding actually produced. A frame is
    # indivisible, so the encoded clip can be up to one frame longer than the
    # request; the plan must follow reality, and the structural sync check then
    # verifies that concatenation did not drift from this plan.
    cursor = 0.0
    for entry in timeline:
        padded_path = out_dir / f"{entry['scene_id']}-padded.mp4"
        pad_video_to(entry["clip"], padded_path, entry["duration_s"], fps,
                     crf=crf, preset=preset)
        actual = probe_video(padded_path)["duration_s"]
        # Point the timeline at the padded piece: it is what the master contains,
        # and the sync check measures the timeline, so the two must be the same file.
        entry["source_clip"] = entry["clip"]
        entry["clip"] = str(padded_path)
        entry["duration_s"] = round(max(float(entry["duration_s"]), actual), 4)
        entry["start_s"] = round(cursor, 4)
        entry["end_s"] = round(cursor + entry["duration_s"], 4)
        cursor = entry["end_s"]
        padded.append(padded_path)

    cut = concat_clips(padded, out_dir / "cut.mp4")

    parts = []
    segments = {segment["id"]: segment for segment in narration["segments"]}
    for entry in timeline:
        segment = segments[entry["scene_id"]]
        pcm = decode_pcm(segment["path"], sample_rate=sample_rate)
        pause = float(segment.get("pause_after_s", 0))
        if pause > 0:
            from ...core.media import silence
            pcm.extend(silence(pause, sample_rate))
        # The audio for a scene must fill its slot exactly. A clip longer than its
        # narration is padded, not shortened, so without this the audio track would
        # finish early and every later scene would drift against its own animation.
        wanted = int(round(entry["duration_s"] * sample_rate))
        if len(pcm) < wanted:
            from ...core.media import silence
            pcm.extend(silence((wanted - len(pcm)) / sample_rate, sample_rate))
        elif len(pcm) > wanted:
            pcm = pcm[:wanted]
        parts.append(pcm)
    track = out_dir / "narration.wav"
    write_wav(track, concat_audio(parts), sample_rate)

    master = out_dir / "master.mp4"
    silent = _is_silent(track)
    # Nothing to normalise when the narration is silent, and loudnorm rejects a
    # target it cannot reach.
    mux_audio(cut, track, master, target_lufs=target_lufs, normalise=not silent)

    cues = []
    by_id = {scene["id"]: scene for scene in script.get("scenes", [])}
    for entry in timeline:
        text = by_id.get(entry["scene_id"], {}).get("narration", "")
        spoken = float(segments[entry["scene_id"]].get("speech_s") or entry["duration_s"])
        cues += split_cue(text, entry["start_s"] + 0.15,
                          entry["start_s"] + min(entry["duration_s"], max(spoken, 0.6)) - 0.05)
    subtitles = write_srt(cues, out_dir / "subtitles.srt")

    info = probe_video(master)
    return {
        "timeline": timeline,
        "master": str(master),
        "subtitles": str(subtitles),
        "narration_track": str(track),
        "duration_s": info["duration_s"],
        "width": info["width"],
        "height": info["height"],
        "fps": info["fps"],
        "silent_narration": silent,
        "loudness": measure_loudness(master) if not silent else {"note": "silent narration"},
    }


def _is_silent(path: Path, threshold: float = 1e-4) -> bool:
    pcm = decode_pcm(path, sample_rate=8000)
    if not pcm:
        return True
    peak = max(abs(sample) for sample in pcm[::max(1, len(pcm) // 40000)])
    return peak < threshold
