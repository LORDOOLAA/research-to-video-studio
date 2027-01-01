"""Which stages and artifacts go out of date when an earlier one changes.

Both maps follow what each stage actually reads, not the order stages are listed in.
"""
from __future__ import annotations

import hashlib
import json

from .errors import StageError

# stage -> the stages it reads from
UPSTREAM = {
    "evaluate": ("discover",),
    "place": ("evaluate",),
    "research": ("evaluate",),
    "verify": ("research",),
    "story": ("verify",),
    "storyboard": ("story",),
    "narrate": ("story",),
    "scenes": ("storyboard", "story"),
    "render": ("scenes", "narrate"),
    "assemble": ("render", "narrate"),
    "qa": ("assemble", "scenes", "story", "verify"),
    "publish": ("qa",),
}

# artifact -> the artifacts it was made from
INPUTS = {
    "analysis": ("evaluation",),
    "claims": ("analysis",),
    "script": ("claims",),
    "storyboard": ("script",),
    "narration": ("script",),
    "scenes": ("storyboard", "script"),
    "timeline": ("scenes", "narration"),
    "qa-report": ("timeline", "scenes", "script", "claims"),
    "publish": ("qa-report",),
}

COMMAND = {
    "claims": "r2v stage submit verify", "script": "r2v stage submit story",
    "storyboard": "r2v stage submit storyboard", "narration": "r2v narrate",
    "scenes": "r2v scenes build", "timeline": "r2v render, then r2v assemble",
    "qa-report": "r2v qa",
}


def dependants(stage: str) -> set[str]:
    found: set[str] = set()
    frontier = [stage]
    while frontier:
        current = frontier.pop()
        for name, upstream in UPSTREAM.items():
            if current in upstream and name not in found:
                found.add(name)
                frontier.append(name)
    return found


def digest(data) -> str:
    text = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def input_digests(store, name: str) -> dict[str, str]:
    return {upstream: digest(store.read(upstream))
            for upstream in INPUTS.get(name, ()) if store.exists(upstream)}


def stale_reasons(store, name: str, seen: set[str] | None = None) -> list[str]:
    """Why ``name`` no longer matches what it was made from, following the chain back."""
    seen = set() if seen is None else seen
    if name in seen or not store.exists(name):
        return []
    seen.add(name)
    reasons: list[str] = []
    for upstream, recorded in (store.envelope(name).get("inputs") or {}).items():
        if not store.exists(upstream):
            reasons.append(f"{name} was made from {upstream}, which is gone")
            continue
        if digest(store.read(upstream)) != recorded:
            again = COMMAND.get(name, f"the stage that writes {name}")
            reasons.append(f"{upstream} changed after {name} was made: run `{again}` again")
        reasons += stale_reasons(store, upstream, seen)
    return reasons


def require_fresh(store, *names: str) -> None:
    seen: set[str] = set()
    reasons: list[str] = []
    for name in names:
        reasons += stale_reasons(store, name, seen)
    if reasons:
        raise StageError("out of date:\n  " + "\n  ".join(reasons))
