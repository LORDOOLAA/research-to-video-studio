"""
PP Brand palette, typography helpers, and background setup.

Every component in this library uses these constants by default.
Import with `from components.brand import *` for convenience.
"""

from manimlib import *

# ── PP Brand Palette ─────────────────────────────────────────
BG_DEEP = "#0D0B10"
BG_SURFACE = "#1A1620"
BG_ELEVATED = "#241F2C"

AMBER = "#D4A039"
AMBER_LIGHT = "#F0C95C"
AMBER_DARK = "#A07828"

LAVENDER = "#8B7EC8"
LAVENDER_LIGHT = "#AEA3DC"

POSITIVE = "#6BAF6E"
NEGATIVE = "#C75D4A"

TEXT_PRIMARY = "#F0E6D8"
TEXT_SECONDARY = "#9A8F82"
TEXT_MUTED = "#5A5260"

STROKE_DIM = "#3A3240"

# ── Semantic role colors ─────────────────────────────────────
# Override these per-video to assign meaning to colors.
ROLE_PRIMARY = AMBER
ROLE_SECONDARY = LAVENDER
ROLE_SUCCESS = POSITIVE
ROLE_ERROR = NEGATIVE


def set_pp_background(scene: Scene) -> None:
    """Set the camera background to PP warm dark."""
    r = int(BG_DEEP[1:3], 16) / 255
    g = int(BG_DEEP[3:5], 16) / 255
    b = int(BG_DEEP[5:7], 16) / 255
    scene.camera.background_rgba = [r, g, b, 1.0]


def pp_text(
    content: str,
    font_size: int = 24,
    color: str = TEXT_PRIMARY,
    weight: str = "NORMAL",
    **kwargs,
) -> Text:
    """Brand-compliant Text with backstroke already applied."""
    t = Text(content, font_size=font_size, color=color, weight=weight, **kwargs)
    t.set_backstroke(BG_DEEP, 4)
    return t


def pp_label(
    content: str, font_size: int = 18, color: str = TEXT_SECONDARY, **kwargs
) -> Text:
    """Small annotation label with backstroke."""
    t = Text(content, font_size=font_size, color=color, **kwargs)
    t.set_backstroke(BG_DEEP, 3)
    return t


def pp_title(content: str, font_size: int = 36, color: str = AMBER, **kwargs) -> Text:
    """Section title with backstroke and bold weight."""
    t = Text(content, font_size=font_size, color=color, weight="BOLD", **kwargs)
    t.set_backstroke(BG_DEEP, 5)
    return t


def pp_tex(
    content: str, font_size: int = 42, color: str = TEXT_PRIMARY, **kwargs
) -> Tex:
    """Math expression with backstroke."""
    t = Tex(content, font_size=font_size, color=color, **kwargs)
    t.set_backstroke(BG_DEEP, 4)
    return t
