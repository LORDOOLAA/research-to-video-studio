"""Subtitles from the timeline.

Cue times come from the measured narration, never from a word-count estimate: a
subtitle that drifts from the voice is worse than no subtitle.
"""
from __future__ import annotations

from pathlib import Path

from ...core.util import srt_timestamp


def write_srt(cues: list[dict], path: str | Path) -> Path:
    """``cues`` entries need start_s, end_s and text."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for index, cue in enumerate(cues, start=1):
        start = max(0.0, float(cue["start_s"]))
        end = max(start + 0.4, float(cue["end_s"]))
        text = " ".join(str(cue.get("text", "")).split())
        lines.append(f"{index}\n{srt_timestamp(start)} --> {srt_timestamp(end)}\n{text}\n")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
