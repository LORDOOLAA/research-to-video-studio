"""
Math visualization components — equations with color-coded terms,
transform machines, derivation chains.

Inspired by the reference frames: math as first-class visual, not afterthought.
"""

from manimlib import *
import numpy as np
from components.brand import (
    BG_DEEP, BG_SURFACE, STROKE_DIM, TEXT_PRIMARY, TEXT_SECONDARY,
    AMBER, AMBER_LIGHT, LAVENDER, POSITIVE, NEGATIVE, pp_tex, pp_label,
)


# ─── Color-Coded Equation ────────────────────────────────────

def colored_equation(
    tex_string: str,
    color_map: dict[str, str] | None = None,
    font_size: int = 42,
    base_color: str = TEXT_PRIMARY,
) -> Tex:
    """Tex equation with specific substrings colored.

    Args:
        tex_string: LaTeX string
        color_map: dict mapping LaTeX substrings to colors.
            Example: {"s": AMBER, "\\omega": LAVENDER}

    Returns Tex object with colored parts and backstroke.
    """
    tex = Tex(tex_string, font_size=font_size, color=base_color)
    tex.set_backstroke(BG_DEEP, 4)

    if color_map:
        for substr, color in color_map.items():
            try:
                tex.set_color_by_tex(substr, color)
            except Exception:
                pass  # substring not found — skip silently

    return tex


def equation_highlight(
    tex: Tex,
    substring: str,
    color: str = AMBER_LIGHT,
    buff: float = 0.08,
) -> VGroup:
    """Highlight a term in a Tex expression with a background rectangle.

    Returns VGroup(highlight_rect, ...) positioned behind the term.
    """
    try:
        part = tex.get_part_by_tex(substring)
    except Exception:
        return VGroup()

    rect = SurroundingRectangle(part, buff=buff)
    rect.set_fill(color, 0.15)
    rect.set_stroke(color, 1.5)

    return VGroup(rect)


# ─── Transform Machine ──────────────────────────────────────

def transform_machine(
    label: str = r"\mathcal{L}",
    width: float = 1.2,
    height: float = 1.4,
    color: str = TEXT_SECONDARY,
    fill_color: str = BG_SURFACE,
) -> VGroup:
    """Visual "machine" icon — hourglass shape with a label inside.

    Inspired by the reference: input equation → machine → output equation.

    Returns VGroup: [0] body_shape, [1] label_tex.
    """
    # Hourglass: top trapezoid + bottom trapezoid
    hw, hh = width / 2, height / 2
    neck = width * 0.35

    # Points: top-left, top-right, neck-right, neck-left (top half)
    # then neck-left, neck-right, bottom-right, bottom-left (bottom half)
    top_half = Polygon(
        np.array([-hw, hh, 0]),
        np.array([hw, hh, 0]),
        np.array([neck / 2, 0, 0]),
        np.array([-neck / 2, 0, 0]),
    )
    bottom_half = Polygon(
        np.array([-neck / 2, 0, 0]),
        np.array([neck / 2, 0, 0]),
        np.array([hw, -hh, 0]),
        np.array([-hw, -hh, 0]),
    )

    for shape in [top_half, bottom_half]:
        shape.set_fill(fill_color, 0.85)
        shape.set_stroke(color, 1.5)

    body = VGroup(top_half, bottom_half)

    lbl = Tex(label, font_size=36, color=color)
    lbl.set_backstroke(BG_DEEP, 4)
    lbl.move_to(body)

    return VGroup(body, lbl)


# ─── Derivation Chain ────────────────────────────────────────

def derivation_step(
    equation: str,
    annotation: str = "",
    eq_color: str = TEXT_PRIMARY,
    ann_color: str = TEXT_SECONDARY,
    font_size: int = 36,
) -> VGroup:
    """Single step in a derivation: equation + optional side annotation.

    Returns VGroup: [0] tex, [1] annotation_text.
    """
    tex = pp_tex(equation, font_size=font_size, color=eq_color)

    ann = VGroup()
    if annotation:
        ann = pp_label(annotation, font_size=16, color=ann_color)
        ann.next_to(tex, RIGHT, buff=0.5)

    return VGroup(tex, ann)


def derivation_chain(
    steps: list[tuple[str, str]],
    spacing: float = 0.8,
    arrow_color: str = STROKE_DIM,
) -> tuple[VGroup, VGroup]:
    """Vertical chain of derivation steps with arrows between.

    Args:
        steps: list of (equation_str, annotation_str) tuples.

    Returns (step_groups, arrows).
    """
    step_groups = VGroup()
    for eq, ann in steps:
        step_groups.add(derivation_step(eq, ann))

    step_groups.arrange(DOWN, buff=spacing)

    arrows = VGroup()
    for i in range(len(step_groups) - 1):
        arrow = Arrow(
            step_groups[i].get_bottom(),
            step_groups[i + 1].get_top(),
            buff=0.1,
            stroke_color=arrow_color,
            stroke_width=1.5,
            max_tip_length_to_length_ratio=0.15,
        )
        arrows.add(arrow)

    return step_groups, arrows


# ─── Small Multiples Grid ───────────────────────────────────

def small_multiples_grid(
    fns: list,
    rows: int = 4,
    cols: int = 5,
    cell_size: float = 1.0,
    x_range: tuple = (-2, 2),
    y_range: tuple = (-1, 1),
    curve_color: str = AMBER_LIGHT,
    grid_color: str = STROKE_DIM,
    cell_gap: float = 0.1,
) -> VGroup:
    """Grid of small function plots — like the S-plane reference.

    Args:
        fns: list of callables, one per cell. len(fns) should be rows*cols.
            Each fn(x) -> y.

    Returns VGroup of cell VGroups, each containing [axes_bg, curve].
    """
    cells = VGroup()

    for idx, fn in enumerate(fns):
        r = idx // cols
        c = idx % cols

        # Cell background
        bg = Square(side_length=cell_size)
        bg.set_fill(BG_SURFACE, 0.4)
        bg.set_stroke(grid_color, 0.5)

        # Mini axes (just lines)
        h_line = Line(
            LEFT * cell_size * 0.4, RIGHT * cell_size * 0.4,
            stroke_color=grid_color, stroke_width=0.5,
        )
        v_line = Line(
            DOWN * cell_size * 0.35, UP * cell_size * 0.35,
            stroke_color=grid_color, stroke_width=0.5,
        )

        # Plot the function
        n_pts = 30
        xs = np.linspace(x_range[0], x_range[1], n_pts)
        pts = []
        for x in xs:
            try:
                y = fn(x)
            except Exception:
                y = 0
            # Map to cell coordinates
            sx = (x - x_range[0]) / (x_range[1] - x_range[0]) * cell_size * 0.8 - cell_size * 0.4
            sy = np.clip(y, y_range[0], y_range[1])
            sy = (sy - y_range[0]) / (y_range[1] - y_range[0]) * cell_size * 0.7 - cell_size * 0.35
            pts.append(np.array([sx, sy, 0]))

        curve = VMobject(
            stroke_color=curve_color, stroke_width=1.2, stroke_opacity=0.8,
        )
        if len(pts) >= 2:
            curve.set_points_smoothly(pts)

        cell = VGroup(bg, h_line, v_line, curve)

        # Position in grid
        x_pos = c * (cell_size + cell_gap)
        y_pos = -r * (cell_size + cell_gap)
        cell.move_to(np.array([x_pos, y_pos, 0]))

        cells.add(cell)

    cells.center()
    return cells
