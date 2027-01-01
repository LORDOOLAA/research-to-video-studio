"""The background contract: no engine paints the channel's ground.

An engine either emits alpha, in which case the compositor paints the ground, or
it paints its own card, in which case the result is *measured* and the verdict is
recorded. Two tiers, because two different things are true:

``strict``  exactly one background value in every sampled frame, within ``delta``
            of the intended ground. The alpha path
            can meet this, because the compositor painted the ground itself.
``themed``  the dominant value covers at least ``share`` of the samples and sits
            within ``delta`` levels of the intended ground. For an engine that
            paints its own card, a lossy encode moves a flat colour by a couple of
            levels; a tolerance of four is a margin, not a loophole.

A clip that meets neither tier fails. That is the whole point: a cream default
leaking into one frame is the failure this exists to catch, and a check that has
never failed is not a check.
"""
from __future__ import annotations

import subprocess

from ...core.media import probe_video


def _rgb(hex_colour: str) -> tuple[int, int, int]:
    value = hex_colour.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def sample_background(clip: str, ground: str, share: float = 0.97,
                      delta: int = 4, margin: float = 0.02) -> dict:
    """Sample points near the frame edge in every frame and classify them."""
    info = probe_video(clip)
    width, height = info["width"], info["height"]
    frame_bytes = width * height * 3
    points = [
        (int(width * margin), int(height * margin)),
        (int(width * (1 - margin)) - 1, int(height * margin)),
        (int(width * margin), int(height * (1 - margin)) - 1),
        (int(width * (1 - margin)) - 1, int(height * (1 - margin)) - 1),
        (width // 2, int(height * margin)),
    ]
    process = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE,
    )
    seen: dict[tuple[int, int, int], int] = {}
    frames = 0
    try:
        while True:
            buffer = process.stdout.read(frame_bytes)
            if not buffer or len(buffer) < frame_bytes:
                break
            frames += 1
            for x, y in points:
                index = (y * width + x) * 3
                key = (buffer[index], buffer[index + 1], buffer[index + 2])
                seen[key] = seen.get(key, 0) + 1
    finally:
        process.stdout.close()
        process.wait()

    if not frames:
        return {"clip": clip, "error": "no frames decoded", "strict": False, "themed": False,
                "pass": False}

    wanted = _rgb(ground)
    total = sum(seen.values())
    dominant, count = max(seen.items(), key=lambda item: item[1])
    distance = max(abs(a - b) for a, b in zip(dominant, wanted))
    # One flat value is not enough: it has to be the intended one.
    on_ground = distance <= delta
    strict = len(seen) == 1 and on_ground
    themed = (count / total) >= share and on_ground
    return {
        "clip": clip,
        "frames": frames,
        "size": [width, height],
        "expected": ground.upper(),
        "dominant": "#%02X%02X%02X" % dominant,
        "dominant_share": round(count / total, 4),
        "delta_from_intent": distance,
        "distinct_values": len(seen),
        "strict": strict,
        "themed": themed,
        "pass": strict or themed,
    }
