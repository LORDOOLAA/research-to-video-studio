"""The adapter registry.

Built-in adapters are constructed lazily so importing the package never shells
out to ``--version``. A channel's engine roots come from configuration, so the
same adapter works whether an engine lives beside the project or in a user's
tools directory.
"""
from __future__ import annotations

from typing import Callable, Iterable

from .base import EngineAdapter

_FACTORIES: dict[str, Callable[[object], EngineAdapter]] = {}
_INSTANCES: dict[str, EngineAdapter] = {}


def register(factory: Callable[[object], EngineAdapter]) -> None:
    """Register an adapter factory, keyed by the adapter id it produces."""
    probe_instance = factory(None)
    _FACTORIES[probe_instance.id] = factory


def _load_builtins() -> None:
    if _FACTORIES:
        return
    from . import (actscene, anima, anatomy, factory, manim, mock, seecode, svg, teardown)  # noqa: F401
    for module in (actscene, mock, svg, manim, seecode, anima, anatomy, factory, teardown):
        register(module.build)


def build_registry(config=None, only: Iterable[str] | None = None) -> dict[str, EngineAdapter]:
    _load_builtins()
    wanted = set(only) if only is not None else set(_FACTORIES)
    out: dict[str, EngineAdapter] = {}
    for adapter_id, factory in _FACTORIES.items():
        if adapter_id not in wanted:
            continue
        out[adapter_id] = factory(config)
    return out


def get_adapter(adapter_id: str, config=None) -> EngineAdapter:
    _load_builtins()
    if adapter_id not in _FACTORIES:
        raise KeyError(f"no adapter {adapter_id!r}; registered: {sorted(_FACTORIES)}")
    return _FACTORIES[adapter_id](config)
