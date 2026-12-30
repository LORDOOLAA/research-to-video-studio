"""Engine selection.

The point of the project is that a video is not one engine's house style, so the
selector is deliberately not "the best engine": it is a filter followed by a
preference, with every refusal recorded.

1. Hard filters, in this order: channel policy, licence class, declared kind,
   duration limit, whether the engine is actually usable here, and whether it can
   plan this scene at all.
2. Preference: the channel's weight for the engine, plus a bonus for an explicit
   hint in the storyboard, minus a penalty when the same engine just ran. The
   penalty is what stops a twenty-scene episode from being twenty diagrams.
3. Ties break on adapter id, so the same inputs always pick the same engine.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ...adapters.base import EngineAdapter, scene_duration, scene_kind


@dataclass
class Selection:
    engine_id: str
    score: float
    reason: str
    rejected: list[dict] = field(default_factory=list)
    plan: object | None = None


class Selector:
    def __init__(self, adapters: dict[str, EngineAdapter], config, probe_cache: dict | None = None):
        self.adapters = adapters
        self.config = config
        self._probes = probe_cache if probe_cache is not None else {}

    def probe(self, engine_id: str):
        if engine_id not in self._probes:
            self._probes[engine_id] = self.adapters[engine_id].probe()
        return self._probes[engine_id]

    def choose(self, scene: dict, previous_engine: str | None = None,
               hint: str | None = None) -> Selection:
        kind = scene_kind(scene)
        duration = scene_duration(scene)
        allow_noncommercial = bool(self.config.get("engines.allow_noncommercial", False))
        reuse_penalty = float(self.config.get("engines.reuse_penalty", 0.35))
        rejected: list[dict] = []
        candidates: list[tuple[float, str, str, object]] = []

        for engine_id in sorted(self.adapters):
            adapter = self.adapters[engine_id]
            caps = adapter.capabilities

            if not self.config.engine_allowed(engine_id):
                rejected.append({"id": engine_id, "why": "not in this channel's engine allow-list"})
                continue
            if not caps.commercial_ok and not allow_noncommercial:
                rejected.append({"id": engine_id,
                                 "why": f"licence is {caps.licence}; the channel has not opted in"})
                continue
            if kind not in caps.kinds:
                rejected.append({"id": engine_id, "why": f"does not declare the {kind!r} kind"})
                continue
            if caps.max_duration_s and duration > caps.max_duration_s:
                rejected.append({"id": engine_id,
                                 "why": f"scene is {duration:.0f}s, over its {caps.max_duration_s:.0f}s limit"})
                continue

            probe = self.probe(engine_id)
            if not probe.available:
                rejected.append({"id": engine_id, "why": f"{probe.status}: {probe.reason}"})
                continue

            plan = adapter.plan(scene, self.config.identity)
            if not plan.ok:
                rejected.append({"id": engine_id, "why": plan.why})
                continue

            score = self.config.engine_preference(engine_id)
            if hint and hint == engine_id:
                score += 0.5
            if previous_engine and previous_engine == engine_id:
                score -= reuse_penalty
            candidates.append((round(score, 4), engine_id, plan.approach, plan))

        if not candidates:
            return Selection("", 0.0, "no engine can render this scene here", rejected, None)

        candidates.sort(key=lambda item: (-item[0], item[1]))
        score, engine_id, approach, plan = candidates[0]
        reason = f"{approach} (score {score:+.2f}"
        if hint == engine_id:
            reason += ", storyboard hint"
        if previous_engine == engine_id:
            reason += ", reuse penalty applied"
        reason += ")"
        return Selection(engine_id, score, reason, rejected, plan)
