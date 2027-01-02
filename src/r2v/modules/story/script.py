"""Structural checks on a script and a storyboard.

These are the checks a script can fail mechanically: a scene with no idea, a
scene too long to hold attention, a claim that does not exist, a runtime that has
drifted from the target. They do not judge whether the story is good, and the
module says so in its output rather than implying otherwise.
"""
from __future__ import annotations

import re

DEFAULT_WORDS_PER_SECOND = 2.4


def words(text: str) -> int:
    return len(re.findall(r"[\w'’-]+", text or ""))


def estimate_seconds(text: str, words_per_second: float = DEFAULT_WORDS_PER_SECOND) -> float:
    return round(words(text) / max(0.1, words_per_second), 2)


def check_script(script: dict, ledger: dict | None = None,
                 words_per_second: float = DEFAULT_WORDS_PER_SECOND,
                 max_scene_s: float = 45.0) -> list[str]:
    problems: list[str] = []
    scenes = script.get("scenes") or []
    if not scenes:
        problems.append("the script has no scenes")
    known_claims = {c["id"] for c in (ledger or {}).get("claims", [])}
    seen_ids: set[str] = set()
    seen_ideas: dict[str, str] = {}

    for scene in scenes:
        sid = scene.get("id", "?")
        if sid in seen_ids:
            problems.append(f"{sid}: duplicate scene id")
        seen_ids.add(sid)
        if not scene.get("idea"):
            problems.append(f"{sid}: no idea field (what does the viewer understand after this scene?)")
        idea_key = (scene.get("idea") or "").strip().lower()
        if idea_key:
            if idea_key in seen_ideas:
                problems.append(f"{sid}: repeats the idea of {seen_ideas[idea_key]} verbatim")
            seen_ideas[idea_key] = sid
        if not scene.get("narration"):
            problems.append(f"{sid}: no narration")
        length = estimate_seconds(scene.get("narration", ""), words_per_second) + float(
            scene.get("pause_after_s", 0) or 0)
        if length > max_scene_s:
            problems.append(
                f"{sid}: {length:.0f}s of narration exceeds the {max_scene_s:.0f}s scene limit; split it"
            )
        for cid in scene.get("claim_ids") or []:
            if known_claims and cid not in known_claims:
                problems.append(f"{sid}: references claim {cid!r}, which is not in the ledger")
    return problems


def storyboard_from_script(script: dict, visual_kinds: dict[str, str] | None = None,
                           words_per_second: float = DEFAULT_WORDS_PER_SECOND) -> dict:
    """A first-cut storyboard: one scene per script scene, timed from its words.

    The visual kind comes from the caller when it has an opinion; otherwise the
    scene is a text card, which is the honest default: the framework should not
    invent a chart for material it has not understood.
    """
    visual_kinds = visual_kinds or {}
    scenes = []
    for scene in script.get("scenes", []):
        duration = estimate_seconds(scene.get("narration", ""), words_per_second) + float(
            scene.get("pause_after_s", 0) or 0)
        scenes.append({
            "id": scene["id"],
            "script_scene_id": scene["id"],
            "duration_s": round(duration, 2),
            "visual_kind": visual_kinds.get(scene["id"], "text_card"),
            "claim_ids": list(scene.get("claim_ids") or []),
            "narration": scene.get("narration", ""),
            "content": {"text": scene.get("idea", "")},
            "transition": scene.get("transition", "cut"),
        })
    total = sum(s["duration_s"] for s in scenes)
    return {"runtime_target_s": round(total, 2), "scenes": scenes}


def check_storyboard(storyboard: dict, script: dict, ledger: dict | None,
                     target_minutes: float = 12.0, tolerance_minutes: float = 4.0,
                     min_scene_s: float = 4.0, max_scene_s: float = 45.0) -> list[str]:
    problems: list[str] = []
    script_ids = {s["id"] for s in script.get("scenes", [])}
    known_claims = {c["id"] for c in (ledger or {}).get("claims", [])}
    seen: set[str] = set()
    total = 0.0
    for scene in storyboard.get("scenes", []):
        sid = scene.get("id", "?")
        if sid in seen:
            problems.append(f"{sid}: duplicate scene id")
        seen.add(sid)
        duration = float(scene.get("duration_s", 0))
        total += duration
        if scene.get("transition") not in (None, "", "cut"):
            problems.append(f"{sid}: transition {scene['transition']!r} is not implemented; only "
                            f"'cut' is, and anything else would be silently ignored")
        if duration < min_scene_s:
            problems.append(f"{sid}: {duration:.1f}s is shorter than the {min_scene_s:.0f}s floor")
        if duration > max_scene_s:
            problems.append(f"{sid}: {duration:.1f}s is longer than the {max_scene_s:.0f}s ceiling")
        if scene.get("script_scene_id") and scene["script_scene_id"] not in script_ids:
            problems.append(f"{sid}: points at script scene {scene['script_scene_id']!r}, which does not exist")
        for cid in scene.get("claim_ids") or []:
            if known_claims and cid not in known_claims:
                problems.append(f"{sid}: references claim {cid!r}, which is not in the ledger")
    from .pacing import check_pacing

    problems.extend(check_pacing(storyboard, script))
    missing = script_ids - seen
    if missing:
        problems.append(f"script scenes with no storyboard entry: {sorted(missing)}")
    minutes = total / 60.0
    if target_minutes and abs(minutes - target_minutes) > tolerance_minutes:
        problems.append(
            f"runtime is {minutes:.1f} min, more than {tolerance_minutes:.0f} min from the "
            f"{target_minutes:.0f} min target"
        )
    return problems
