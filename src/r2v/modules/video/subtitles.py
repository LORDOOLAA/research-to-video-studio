"""Subtitles from the timeline.

Cue times come from the measured narration, never from a word-count estimate: a
subtitle that drifts from the voice is worse than no subtitle.
"""
from __future__ import annotations

from pathlib import Path

from ...core.util import srt_timestamp


# Two lines of about forty two characters: what a viewer can read in one glance.
MAX_CUE = 84


def split_cue(text: str, start: float, end: float, limit: int = MAX_CUE) -> list[dict]:
    """One scene's narration as short cues, sharing its time by length.

    The scene's start and end are measured; where each line falls inside them is
    estimated from its length, not from the audio.
    """
    chunks: list[str] = []
    current = ""
    for word in str(text).split():
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > limit:
            chunks.append(current)
            current = word
        else:
            current = candidate
        # A sentence that is long enough to stand alone ends its cue.
        if current.endswith((".", "?", "!")) and len(current) >= limit // 2:
            chunks.append(current)
            current = ""
    if current:
        chunks.append(current)
    total = sum(len(chunk) for chunk in chunks)
    cues, at = [], start
    for chunk in chunks:
        length = (end - start) * len(chunk) / total
        cues.append({"start_s": round(at, 3), "end_s": round(at + length, 3), "text": chunk})
        at += length
    return cues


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
