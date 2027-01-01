"""The three things a person approves: the claims, the script and the finished video.

An approval is bound to the exact content by hash, so any change voids it. It is a
record and a speed bump, not a security boundary: anything able to write the project
folder can write an approval. The command refuses to run without a terminal so that a
script or an agent does not approve its own work by accident.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from .errors import StageError
from .freshness import digest
from .util import now_iso

GATES = ("claims", "script", "final")


def content_digest(store, gate: str) -> str:
    if gate not in GATES:
        raise StageError(f"unknown approval {gate!r}; known: {', '.join(GATES)}")
    if gate != "final":
        if not store.exists(gate):
            raise StageError(f"there is no {gate} to approve yet")
        return digest(store.read(gate))
    if not store.exists("timeline"):
        raise StageError("there is no video to approve yet")
    master = Path(store.read("timeline")["master"])
    if not master.is_file():
        raise StageError(f"the video is missing: {master}")
    sha = hashlib.sha256()
    with master.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            sha.update(block)
    return sha.hexdigest()


def record(project, store, gate: str, by: str) -> dict:
    if not by.strip():
        raise StageError("an approval needs the name of the person approving")
    entry = {"by": by.strip(), "at": now_iso(), "sha256": content_digest(store, gate)}
    project.meta.setdefault("approvals", {})[gate] = entry
    project.save()
    return entry


def require_approval(project, store, gate: str) -> dict:
    entry = (project.meta.get("approvals") or {}).get(gate)
    how = f"a person has to run `r2v approve {gate} --by <name>`"
    if not entry:
        raise StageError(f"no approval of the {'video' if gate == 'final' else gate} yet: {how}")
    if entry.get("sha256") != content_digest(store, gate):
        raise StageError(f"the {'video' if gate == 'final' else gate} changed after "
                         f"{entry.get('by')} approved it: {how} again")
    return entry
