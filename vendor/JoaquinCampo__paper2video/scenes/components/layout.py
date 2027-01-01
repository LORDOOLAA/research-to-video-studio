"""
Layout components — pipeline flows, split panels, grids.

These handle spatial arrangement and connectivity between blocks,
enforcing the "fill the frame" and "no wasted space" principles.
"""

from manimlib import *
import numpy as np
from components.brand import (
    BG_DEEP, STROKE_DIM, TEXT_PRIMARY, TEXT_SECONDARY, AMBER, POSITIVE, pp_label,
)
from components.blocks import arch_block_icon


# ─── Pipeline Flow ───────────────────────────────────────────

def pipeline_flow(
    stages: list[tuple[str, str]],
    spacing: float = 2.5,
    arrow_color: str = STROKE_DIM,
    icon_size: float = 0.8,
) -> tuple[VGroup, VGroup, VGroup]:
    """Left-to-right pipeline with arrow-connected blocks.

    Args:
        stages: list of (name, accent_color) tuples
        spacing: horizontal spacing between block centers
        arrow_color: color for connecting arrows

    Returns (blocks, arrows, labels) where:
        blocks: VGroup of arch_block_icon
        arrows: VGroup of Arrow connecting them
        labels: VGroup of edge labels (empty, can be filled later)
    """
    blocks = VGroup()
    for name, color in stages:
        block = arch_block_icon(name, accent_color=color, size=icon_size)
        blocks.add(block)

    blocks.arrange(RIGHT, buff=spacing - icon_size * 1.6)

    arrows = VGroup()
    for i in range(len(blocks) - 1):
        arrow = Arrow(
            blocks[i].get_right(),
            blocks[i + 1].get_left(),
            buff=0.08,
            stroke_color=arrow_color,
            stroke_width=2,
            max_tip_length_to_length_ratio=0.15,
        )
        arrows.add(arrow)

    return blocks, arrows, VGroup()


def pipeline_flow_vertical(
    stages: list[tuple[str, str]],
    spacing: float = 1.8,
    arrow_color: str = STROKE_DIM,
    icon_size: float = 0.8,
) -> tuple[VGroup, VGroup]:
    """Top-to-bottom pipeline variant.

    Returns (blocks, arrows).
    """
    blocks = VGroup()
    for name, color in stages:
        block = arch_block_icon(name, accent_color=color, size=icon_size)
        blocks.add(block)

    blocks.arrange(DOWN, buff=spacing - icon_size)

    arrows = VGroup()
    for i in range(len(blocks) - 1):
        arrow = Arrow(
            blocks[i].get_bottom(),
            blocks[i + 1].get_top(),
            buff=0.06,
            stroke_color=arrow_color,
            stroke_width=1.5,
            max_tip_length_to_length_ratio=0.15,
        )
        arrows.add(arrow)

    return blocks, arrows


# ─── Split Panel ─────────────────────────────────────────────

def split_panel(
    left_label: str = "A",
    right_label: str = "B",
    left_color: str = AMBER,
    right_color: str = "#8B7EC8",
    divider_color: str = STROKE_DIM,
    label_size: int = 28,
) -> tuple[VGroup, dict]:
    """Vertical split panel for side-by-side comparison.

    Returns (group, zones) where zones is:
        {"left_center": point, "right_center": point,
         "left_label": Text, "right_label": Text,
         "divider": DashedLine}

    Children should be positioned relative to zones["left_center"] etc.
    """
    divider = DashedLine(
        UP * 3.5, DOWN * 3.5,
        stroke_color=divider_color, stroke_width=1.5,
    )

    left_lbl = pp_label(left_label, font_size=label_size, color=left_color)
    left_lbl.move_to(LEFT * 3.5 + UP * 3.2)

    right_lbl = pp_label(right_label, font_size=label_size, color=right_color)
    right_lbl.move_to(RIGHT * 3.5 + UP * 3.2)

    group = VGroup(divider, left_lbl, right_lbl)
    zones = {
        "left_center": LEFT * 3.5,
        "right_center": RIGHT * 3.5,
        "left_label": left_lbl,
        "right_label": right_lbl,
        "divider": divider,
    }
    return group, zones


# ─── Fan-Out Arrows ──────────────────────────────────────────

def fan_out(
    source_point: np.ndarray,
    targets: list[np.ndarray],
    colors: list[str] | None = None,
    stroke_width: float = 2,
) -> VGroup:
    """Animated fan-out arrows from one source to multiple targets.

    Returns VGroup of Arrows.
    """
    if colors is None:
        colors = [STROKE_DIM] * len(targets)
    arrows = VGroup()
    for target, color in zip(targets, colors):
        arrow = Arrow(
            source_point, target,
            buff=0.06,
            stroke_color=color,
            stroke_width=stroke_width,
            max_tip_length_to_length_ratio=0.15,
        )
        arrows.add(arrow)
    return arrows


# ─── Two-Tower Layout ────────────────────────────────────────

def two_tower(
    left_title: str = "User Tower",
    left_subtitle: str = "",
    right_title: str = "Candidate Tower",
    right_subtitle: str = "",
    left_color: str = "#4DB6AC",
    right_color: str = POSITIVE,
    tower_width: float = 4.0,
    tower_height: float = 5.5,
    gap: float = 1.5,
) -> tuple[VGroup, dict]:
    """Two-tower architecture layout.

    Returns (group, parts) where parts has:
        {"left_tower": VGroup, "right_tower": VGroup,
         "left_body": rect, "right_body": rect,
         "divider": DashedLine}
    """
    from components.blocks import arch_block

    left = arch_block(
        left_title, left_subtitle,
        width=tower_width, height=tower_height,
        accent_color=left_color,
    )
    right = arch_block(
        right_title, right_subtitle,
        width=tower_width, height=tower_height,
        accent_color=right_color,
    )

    left.move_to(LEFT * (tower_width / 2 + gap / 2))
    right.move_to(RIGHT * (tower_width / 2 + gap / 2))

    divider = DashedLine(
        UP * (tower_height / 2 + 0.3),
        DOWN * (tower_height / 2 + 0.3),
        stroke_color=STROKE_DIM, stroke_width=1,
    )

    group = VGroup(left, divider, right)
    parts = {
        "left_tower": left,
        "right_tower": right,
        "left_body": left[0],
        "right_body": right[0],
        "divider": divider,
    }
    return group, parts
