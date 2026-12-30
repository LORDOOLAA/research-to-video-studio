"""Compositing: fit every clip into the channel frame and own the ground.

Each rendered clip is normalised, its background is measured, and the result is
recorded per scene. The compositor never claims a background is controlled when
the engine painted it: it records which path ran and what the pixels say.
"""
from __future__ import annotations

from pathlib import Path

from ...core.media import normalise_clip, probe_video
from .background import sample_background


def composite(clips: list[dict], out_dir: str | Path, config) -> list[dict]:
    """``clips`` entries need scene_id, clip, engine, alpha. Returns timeline clips."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    width = int(config.get("video.width", 1920))
    height = int(config.get("video.height", 1080))
    fps = int(config.get("video.fps", 30))
    ground = config.identity["ground"]
    crf = int(config.get("video.crf", 18))
    preset = str(config.get("video.preset", "veryfast"))

    composed: list[dict] = []
    for entry in clips:
        source = Path(entry["clip"])
        target = out_dir / f"{entry['scene_id']}-flat.mp4"
        result = normalise_clip(source, target, width, height, fps, ground, crf=crf, preset=preset)
        check = sample_background(str(target), ground,
                                  share=float(config.get("qa.background_share", 0.97)),
                                  delta=int(config.get("qa.background_delta", 4)))
        composed.append({
            "scene_id": entry["scene_id"],
            "clip": str(target),
            "source_clip": str(source),
            "engine": entry["engine"],
            "alpha": bool(entry.get("alpha", False)),
            "duration_s": probe_video(target)["duration_s"],
            "normalisation": result["method"],
            "background_controlled": result["background_controlled"],
            "background_check": check,
        })
    return composed


def check_background(clip: str, ground: str, share: float = 0.97, delta: int = 4) -> dict:
    return sample_background(clip, ground, share=share, delta=delta)
