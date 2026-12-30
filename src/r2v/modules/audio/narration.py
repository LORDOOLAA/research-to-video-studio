"""Narration, measured rather than estimated.

One file per scene, not one continuous read: a single read is what makes synthetic
narration sound synthetic, and per-scene files let the timeline place each scene's
audio exactly where its animation expects it.

The durations in the narration artifact are read back from the files on disk. A
provider that reports a duration it did not produce is corrected here.
"""
from __future__ import annotations

from pathlib import Path

from ...core.media import wav_duration
from ...core.util import sha256_text
from ..story.script import words


def narrate(script: dict, out_dir: str | Path, provider, config,
            voice: str = "", speed: float = 1.0) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pause = float(config.get("audio.pause_after_s", 0.6))
    segments = []
    for scene in script.get("scenes", []):
        text = scene.get("narration", "")
        path = out_dir / f"{scene['id']}.wav"
        report = provider.synthesize(text, str(path), voice, speed)
        measured = wav_duration(path)
        pause_after = float(scene.get("pause_after_s", pause) or 0.0)
        segments.append({
            "id": scene["id"],
            "path": str(path),
            "duration_s": round(measured + pause_after, 4),
            "speech_s": round(measured, 4),
            "pause_after_s": pause_after,
            "words": int(report.get("words", words(text))),
            "text_sha256": sha256_text(text),
            "voice": voice or provider.id,
            "measured": True,
        })
    total = round(sum(segment["duration_s"] for segment in segments), 4)
    return {
        "provider": provider.id,
        "voice": voice or provider.id,
        "sample_rate": int(config.get("audio.sample_rate", 24000)),
        "segments": segments,
        "total_s": total,
    }


def segment_durations(narration: dict) -> dict[str, float]:
    return {segment["id"]: float(segment["duration_s"]) for segment in narration["segments"]}
