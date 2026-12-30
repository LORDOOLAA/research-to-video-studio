"""Visual engine adapters.

An adapter is the only place in the framework that knows an engine's command
line. Everything above it speaks ``probe``, ``plan`` and ``render``.
"""
from .base import (Capabilities, EngineAdapter, EnginePlan, ProbeResult,  # noqa: F401
                   RenderContext, RenderResult)
from .registry import build_registry, get_adapter, register  # noqa: F401
