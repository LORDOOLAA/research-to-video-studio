"""Anima: biology and pharmacology figures.

Its pages paint their own card background inside the SVG, which is why the
capture step sets the card variables to transparent before screenshotting: CSS
alone cannot remove a shape the figure drew.

Unverified in this repository's CI (Anima is not installed there).
"""
from __future__ import annotations

from ._page_engine import PageEngineAdapter
from .base import Capabilities


class AnimaAdapter(PageEngineAdapter):
    id = "anima"
    capabilities = Capabilities(
        kinds=("molecular_mechanism", "diagram"),
        transparency=False, video_out=False, deterministic=False, licence="MIT",
        requires=("node", "chrome", "anima"),
        notes="Biological figures. Card background must be forced transparent at capture.",
    )
    env_var = "R2V_ANIMA_ROOT"
    marker = "SKILL.md"
    build_cmd = ("node", "examples/{template}/build.mjs")
    page_hint = "*.html"


def build(config=None) -> AnimaAdapter:
    return AnimaAdapter(config)
