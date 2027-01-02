"""Pacing: which narration sentence a visual event belongs to, and when it happens.

The film that was unwatchable was not a rendering failure. Its scenes had sentences going
by with nothing happening on screen, and no schema said a sentence needs a visual event, so
nobody could see the hole until the film was watched.

The shape is the one the corrected storyboard uses (``r2v-storyboard/pacing-1``):

    "sentences": [{"beat": 1, "start_s": 0.0, "end_s": 4.05, "text": "..."}],
    "pacing": {"rule": "no narration stretch longer than 6.0 s without a visual event",
               "events": [{"beat": 1, "at_s": 0.9, "end_s": 4.0, "target": "grid",
                           "why": "the table draws itself through the first sentence"}],
               "measured_gaps_over_6s": []}

- ``beat`` is a one-based index into the scene's narration sentences.
- ``at_s`` is absolute seconds into the scene; a renderer places the event here instead of
  spreading it on its own schedule.
- ``end_s`` is the second a drawing completes, and null for an event that lands in an
  instant. A draw span counts as a visual event for its whole length. ``draw_to_s`` is
  accepted as the same thing under the name the first brief used.
- ``target`` names what the event happens to. It may be a content item or a direction for
  the renderer that is not an object, so it is not checked against the content.
- ``why`` is the reason the event is there, and it is required: an event without a reason
  cannot be reviewed.

Every key is additive. A storyboard with no sentences and no pacing validates unchanged,
and a renderer that does not understand pacing keeps its own schedule.

What refuses:

- a sentence with no visual event of its own;
- a stretch of the scene longer than the rule's limit with nothing happening at all;
- a beat past the last sentence, a time outside the scene, a drawing that finishes before
  it starts, or an event with no reason.
"""
from __future__ import annotations

import re

SENTENCE = re.compile(r"[^.!?]+[.!?]*")
DEFAULT_GAP_S = 6.0


def sentences(narration: str) -> list[str]:
    """The scene's narration, split where a reader hears a sentence end."""
    return [part.strip() for part in SENTENCE.findall(narration or "") if part.strip()]


def _spoken(scene: dict, script_scene: dict | None) -> list[str]:
    measured = scene.get("sentences")
    if isinstance(measured, list) and measured:
        return [entry.get("text", "") for entry in measured]
    narration = scene.get("narration") or (script_scene or {}).get("narration", "")
    return sentences(narration)


def events_of(scene: dict) -> tuple[list[dict], bool]:
    """The scene's visual events, and whether they came from a declared pacing block."""
    pacing = scene.get("pacing")
    if isinstance(pacing, dict) and isinstance(pacing.get("events"), list):
        return [event for event in pacing["events"] if isinstance(event, dict)], True
    content = scene.get("content") or {}
    items = content.get("items")
    if isinstance(items, list):
        return [item for item in items if isinstance(item, dict)], False
    return [], False


def _end_of(event: dict):
    for key in ("end_s", "draw_to_s"):
        if key in event:
            return event[key]
    return None


def _gap_rule(scene: dict) -> float:
    rule = (scene.get("pacing") or {}).get("rule") or ""
    found = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*s", rule)
    return float(found.group(1)) if found else DEFAULT_GAP_S


def check_pacing(storyboard: dict, script: dict) -> list[str]:
    """Refuse dead time: a sentence nobody draws, a gap with nothing in it, a bad time."""
    problems: list[str] = []
    script_by_id = {scene.get("id"): scene for scene in (script or {}).get("scenes", [])}
    for scene in storyboard.get("scenes", []):
        sid = scene.get("id", "?")
        events, declared = events_of(scene)
        if not events:
            continue  # unpaced: the renderer keeps its own schedule
        spoken = _spoken(scene, script_by_id.get(scene.get("script_scene_id") or sid))
        duration = float(scene.get("duration_s") or 0.0)
        beats = [event.get("beat") for event in events if event.get("beat") is not None]
        if not beats:
            continue  # no beats at all: the renderer's own behaviour, unchanged
        spans: list[tuple[float, float]] = []
        for event in events:
            beat = event.get("beat")
            name = event.get("target") or event.get("id") or event.get("type") or "an event"
            if declared and not str(event.get("why") or "").strip():
                problems.append(f"{sid}: the event on {name} has no reason. Every pacing "
                                f"event says why it is there, or nobody can review it.")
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
            at_s = event.get("at_s")
            if at_s is not None:
                if not isinstance(at_s, (int, float)) or isinstance(at_s, bool):
                    problems.append(f"{sid}: {name} has at_s {at_s!r}, which is not a time.")
                elif not 0 <= float(at_s) <= duration:
                    problems.append(f"{sid}: {name} is placed at {at_s}s, outside the scene's "
                                    f"{duration:g}s.")
                else:
                    end = _end_of(event)
                    if isinstance(end, (int, float)) and not isinstance(end, bool):
                        if float(end) <= float(at_s):
                            problems.append(f"{sid}: {name} finishes drawing at {end}s, which "
                                            f"is not after it starts at {at_s}s.")
                        elif float(end) > duration:
                            problems.append(f"{sid}: {name} finishes drawing at {end}s, outside "
                                            f"the scene's {duration:g}s.")
                        else:
                            spans.append((float(at_s), float(end)))
                    elif end is not None:
                        problems.append(f"{sid}: {name} has an end of {end!r}, which is not a "
                                        f"time or null.")
                    else:
                        spans.append((float(at_s), float(at_s)))
        covered = {beat for beat in beats if isinstance(beat, int)}
        for index, sentence in enumerate(spoken, start=1):
            if index not in covered:
                short = sentence if len(sentence) <= 70 else sentence[:67] + "..."
                problems.append(
                    f"{sid}: sentence {index} of {len(spoken)} has no visual event: {short!r}. "
                    f"A sentence nobody draws is a sentence the film skips.")
        limit = _gap_rule(scene)
        cursor = 0.0
        for start, end in sorted(spans):
            if start - cursor > limit:
                problems.append(
                    f"{sid}: {start - cursor:.1f}s from {cursor:.1f}s to {start:.1f}s has "
                    f"nothing happening, and the rule allows {limit:g}s. Dead time nobody "
                    f"planned is the defect this check exists for.")
            cursor = max(cursor, end)
        if duration - cursor > limit:
            problems.append(
                f"{sid}: {duration - cursor:.1f}s from {cursor:.1f}s to {duration:.1f}s has "
                f"nothing happening, and the rule allows {limit:g}s.")
    return problems
