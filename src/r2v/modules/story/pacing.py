"""Pacing: a content item may say which sentence it belongs to, and when it happens.

The unwatchable film was not a rendering failure. Its scenes had sentences with nothing
happening on screen while they were spoken, and no schema said a sentence needs a visual
event, so nobody could see the hole until the film was watched.

Three keys, all optional, so an old renderer ignores them and an old storyboard still
validates:

- ``beat``: a one-based index into the scene's narration sentences. The item belongs to
  that sentence.
- ``at_s``: absolute seconds into the scene. A renderer that understands pacing places
  the item here instead of spreading it on its own schedule.
- ``draw_to_s``: for an object that draws, the second the drawing completes. The span
  counts as a visual event for its whole length.

The rule that refuses: once a scene is paced - that is, once any of its content items
carries a beat - every sentence of its narration has to have a visual event. A sentence
nobody draws is a sentence the film skips.
"""
from __future__ import annotations

import re

SENTENCE = re.compile(r"[^.!?]+[.!?]*")


def sentences(narration: str) -> list[str]:
    """The scene's narration, split where a reader hears a sentence end."""
    parts = [part.strip() for part in SENTENCE.findall(narration or "")]
    return [part for part in parts if part]


def items_of(scene: dict) -> list[dict]:
    content = scene.get("content") or {}
    items = content.get("items")
    if isinstance(items, list):
        return [item for item in items if isinstance(item, dict)]
    return []


def check_pacing(storyboard: dict, script: dict) -> list[str]:
    """Refuse a paced scene whose sentences have no visual event, and bad placements."""
    problems: list[str] = []
    script_by_id = {scene.get("id"): scene for scene in (script or {}).get("scenes", [])}
    for scene in storyboard.get("scenes", []):
        sid = scene.get("id", "?")
        items = items_of(scene)
        if not items:
            continue  # unpaced: the renderer keeps its own schedule
        spoken = sentences((script_by_id.get(scene.get("script_scene_id") or sid) or {})
                           .get("narration", ""))
        duration = float(scene.get("duration_s") or 0.0)
        beats = [item.get("beat") for item in items if item.get("beat") is not None]
        if not beats:
            continue  # paced keys absent: the renderer's own behaviour, unchanged
        for item in items:
            beat = item.get("beat")
            name = item.get("id") or item.get("type") or "an item"
            if beat is None:
                continue
            if isinstance(beat, bool) or not isinstance(beat, int):
                problems.append(f"{sid}: {name} has beat {beat!r}, which is not a sentence "
                                f"number. A beat is a whole number from 1.")
                continue
            if not 1 <= beat <= len(spoken):
                problems.append(f"{sid}: {name} points at sentence {beat}, and this scene "
                                f"has {len(spoken)} sentence(s).")
                continue
            at_s = item.get("at_s")
            if at_s is not None:
                if not isinstance(at_s, (int, float)) or isinstance(at_s, bool):
                    problems.append(f"{sid}: {name} has at_s {at_s!r}, which is not a time.")
                elif not 0 <= float(at_s) <= duration:
                    problems.append(f"{sid}: {name} is placed at {at_s}s, outside the scene's "
                                    f"{duration:g}s.")
            draw_to = item.get("draw_to_s")
            if draw_to is not None:
                if not isinstance(draw_to, (int, float)) or isinstance(draw_to, bool):
                    problems.append(f"{sid}: {name} has draw_to_s {draw_to!r}, which is not a "
                                    f"time.")
                elif at_s is not None and float(draw_to) <= float(at_s):
                    problems.append(f"{sid}: {name} finishes drawing at {draw_to}s, which is "
                                    f"not after it starts at {at_s}s.")
                elif not 0 < float(draw_to) <= duration:
                    problems.append(f"{sid}: {name} finishes drawing at {draw_to}s, outside "
                                    f"the scene's {duration:g}s.")
        covered = {beat for beat in beats if isinstance(beat, int)}
        for index, sentence in enumerate(spoken, start=1):
            if index not in covered:
                short = sentence if len(sentence) <= 70 else sentence[:67] + "..."
                problems.append(
                    f"{sid}: sentence {index} of {len(spoken)} has no visual event: {short!r}. "
                    f"A sentence nobody draws is a sentence the film skips.")
    return problems
