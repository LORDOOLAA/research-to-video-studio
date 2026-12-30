"""The adapter contract.

Three methods, and each has one job that a caller must be able to trust:

``probe``   is this engine usable *here*? "Absent" and "installed but broken" are
            different answers and both are reported with a reason, because one
            means "install it" and the other means "something is wrong".
``plan``    can this engine do this scene, and how? A refusal is a normal
            outcome: the selector moves to the next candidate and records why.
``render``  produce a clip and the facts about it. A clip that does not exist,
            is empty, or has no frames is a failure, not a result.

Adding an engine is one file implementing these three, plus a documentation page.
The selector, compositor and QA checks do not change.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class Capabilities:
    kinds: tuple[str, ...]          # visual kinds this engine can render
    transparency: bool              # can it emit alpha?
    video_out: bool                 # does it render video itself, or need capture?
    deterministic: bool             # can it be stepped to an exact time (seek)?
    licence: str                    # "MIT", "Apache-2.0", "noncommercial", ...
    requires: tuple[str, ...] = ()  # binaries or packages it needs
    max_duration_s: float | None = None
    notes: str = ""

    @property
    def commercial_ok(self) -> bool:
        return self.licence != "noncommercial"


@dataclass
class ProbeResult:
    available: bool
    status: str            # "usable" | "unusable" | "absent"
    reason: str = ""
    version: str = ""

    @classmethod
    def usable(cls, version: str = "", reason: str = "") -> "ProbeResult":
        return cls(True, "usable", reason, version)

    @classmethod
    def absent(cls, reason: str) -> "ProbeResult":
        return cls(False, "absent", reason)

    @classmethod
    def unusable(cls, reason: str) -> "ProbeResult":
        return cls(False, "unusable", reason)


@dataclass
class EnginePlan:
    ok: bool
    approach: str = ""
    why: str = ""

    @classmethod
    def refuse(cls, why: str) -> "EnginePlan":
        return cls(False, "", why)


@dataclass
class RenderContext:
    workdir: Path
    media_dir: Path
    fps: int
    width: int
    height: int
    ground: str
    identity: dict
    crf: int = 18
    preset: str = "veryfast"
    extra: dict = field(default_factory=dict)


@dataclass
class RenderResult:
    scene_id: str
    engine: str
    clip: str | None
    alpha: bool
    duration_s: float
    frames: int
    log: str = ""
    facts: dict = field(default_factory=dict)
    workdir: str | None = None

    @property
    def ok(self) -> bool:
        return bool(self.clip) and self.frames > 0 and self.duration_s > 0


@runtime_checkable
class EngineAdapter(Protocol):
    id: str
    capabilities: Capabilities

    def probe(self) -> ProbeResult: ...

    def plan(self, scene: dict, identity: dict) -> EnginePlan: ...

    def render(self, scene: dict, ctx: RenderContext) -> RenderResult: ...


def scene_duration(scene: dict) -> float:
    return float((scene.get("duration") or {}).get("target_s", 0.0))


def scene_kind(scene: dict) -> str:
    return (scene.get("visual") or {}).get("kind", "")


def scene_content(scene: dict) -> dict:
    return (scene.get("visual") or {}).get("content") or {}


def require_kind(capabilities: Capabilities, kind: str) -> EnginePlan | None:
    if kind not in capabilities.kinds:
        return EnginePlan.refuse(
            f"does not declare the {kind!r} kind (declares: {', '.join(capabilities.kinds)})"
        )
    return None
