"""Factory: a discrete-event production line in one page.

Every number it shows is computed by the simulation behind it, which is why it is
the right engine for a manufacturing scene and the wrong one for a decorative
factory illustration.

Unverified in this repository's CI.
"""
from __future__ import annotations

from ._page_engine import PageEngineAdapter
from .base import Capabilities


class FactoryAdapter(PageEngineAdapter):
    id = "factory"
    capabilities = Capabilities(
        kinds=("manufacturing_line",),
        transparency=False, video_out=False, deterministic=False, licence="MIT",
        requires=("node", "chrome", "factory"),
        notes="Discrete-event simulation; throughput and utilisation come from the model.",
    )
    env_var = "R2V_FACTORY_ROOT"
    marker = "SKILL.md"
    build_cmd = ("node", "runtime/app.js", "--spec", "examples/{template}/spec.js")
    page_hint = "*.html"


def build(config=None) -> FactoryAdapter:
    return FactoryAdapter(config)
