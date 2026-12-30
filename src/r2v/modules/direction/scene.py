"""Building the scene/1 specifications an engine receives.

A scene spec carries intent, content and constraints, and nothing about how any
engine works. That separation is what lets the same storyboard be re-rendered by
a different engine later without rewriting the episode.
"""
from __future__ import annotations

from ...adapters.base import scene_duration
from .selector import Selector


def build_scenes(storyboard: dict, script: dict, identity: dict, selector: Selector,
                 config, episode: str = "") -> dict:
    by_id = {scene["id"]: scene for scene in script.get("scenes", [])}
    scenes: list[dict] = []
    previous_engine: str | None = None

    for index, entry in enumerate(storyboard.get("scenes", [])):
        script_scene = by_id.get(entry.get("script_scene_id") or entry["id"], {})
        scene = {
            "id": entry["id"],
            "index": index,
            "act": int(script_scene.get("act", entry.get("act", 1)) or 1),
            "beat_ids": list(entry.get("beat_ids") or []),
            "intent": str(script_scene.get("idea") or entry.get("intent") or ""),
            "narration": str(entry.get("narration") or script_scene.get("narration") or ""),
            "visual": {
                "kind": entry["visual_kind"],
                "content": dict(entry.get("content") or {}),
                "must_remain_visible": list(entry.get("must_remain_visible") or []),
            },
            "engine": {"id": "", "reason": ""},
            "duration": {
                "target_s": round(float(entry.get("duration_s", 0)), 3),
                "min_s": float(config.get("direction.min_scene_s", 4.0)),
                "max_s": float(config.get("direction.max_scene_s", 45.0)),
                "narration_ids": [entry["id"]],
            },
            "constraints": {
                "min_font_px": int(config.get("direction.min_font_px", 24)),
                "safe_area": float(identity.get("safe_area", 0.05)),
                "allow_transparency": bool(config.get("direction.allow_transparency", True)),
            },
            "provenance": list(entry.get("claim_ids") or []),
        }
        if not scene["intent"]:
            scene["intent"] = str(entry.get("content", {}).get("title") or entry["id"])
        selection = selector.choose(scene, previous_engine=previous_engine,
                                    hint=entry.get("engine"))
        scene["engine"] = {
            "id": selection.engine_id,
            "reason": selection.reason,
            "score": selection.score,
            "rejected": selection.rejected,
        }
        if selection.engine_id:
            previous_engine = selection.engine_id
        scenes.append(scene)

    return {"episode": episode, "identity": identity, "scenes": scenes}


def check_scenes(scenes: dict, storyboard: dict, config) -> list[str]:
    """Problems that make the set of scenes unusable before anything renders."""
    problems: list[str] = []
    if not scenes.get("scenes"):
        return ["no scenes were produced"]
    max_s = float(config.get("direction.max_scene_s", 45.0))
    min_s = float(config.get("direction.min_scene_s", 4.0))
    storyboard_ids = {entry["id"] for entry in storyboard.get("scenes", [])}
    seen: set[str] = set()
    for scene in scenes["scenes"]:
        sid = scene["id"]
        if sid in seen:
            problems.append(f"{sid}: duplicate scene id")
        seen.add(sid)
        if sid not in storyboard_ids:
            problems.append(f"{sid}: not in the storyboard")
        if not scene["engine"]["id"]:
            problems.append(f"{sid}: no engine can render it here ({scene['engine']['reason']})")
        duration = scene_duration(scene)
        if duration <= 0:
            problems.append(f"{sid}: no duration")
        elif duration < min_s:
            problems.append(f"{sid}: {duration:.1f}s is below the {min_s:.0f}s floor")
        elif duration > max_s:
            problems.append(f"{sid}: {duration:.1f}s is above the {max_s:.0f}s ceiling")
        if not scene["visual"]["content"]:
            problems.append(f"{sid}: visual content is empty")
    missing = storyboard_ids - seen
    if missing:
        problems.append(f"storyboard scenes missing from the scene list: {sorted(missing)}")
    return problems
