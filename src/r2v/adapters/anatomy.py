"""Anatomy: isometric technical figures, and A4 print output.

Same engine family as Anima (shared iso kit), different examples and a print path.
Unverified in this repository's CI.
"""
from __future__ import annotations

from ._page_engine import PageEngineAdapter
from .base import Capabilities


class AnatomyAdapter(PageEngineAdapter):
    id = "anatomy"
    capabilities = Capabilities(
        kinds=("mechanical_system", "diagram"),
        transparency=False, video_out=False, deterministic=False, licence="MIT",
        requires=("node", "chrome", "anatomy"),
        notes="Isometric figures with a geometry audit (build.mjs --audit).",
    )
    env_var = "R2V_ANATOMY_ROOT"
    marker = "SKILL.md"
    build_cmd = ("node", "examples/{template}/build.mjs")
    page_hint = "*.html"


def build(config=None) -> AnatomyAdapter:
    return AnatomyAdapter(config)
