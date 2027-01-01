"""
Curve and graph components — training curves, loss plots, sigmoid traces.

These provide pre-styled Axes and curve builders with brand colors,
avoiding the bare-bones "two lines on black void" problem.
"""

from manimlib import *
import numpy as np
from components.brand import (
    BG_DEEP, STROKE_DIM, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    AMBER, LAVENDER, POSITIVE, NEGATIVE, pp_label, pp_text,
)


# ─── Styled Axes ─────────────────────────────────────────────

def pp_axes(
    x_range: tuple = (0, 100, 20),
    y_range: tuple = (0, 1.0, 0.25),
    width: float = 8.0,
    height: float = 4.5,
    x_label: str = "",
    y_label: str = "",
    axis_color: str = STROKE_DIM,
) -> tuple[Axes, VGroup]:
    """Brand-styled Axes with optional axis labels.

    Returns (axes, labels_group) where labels_group contains
    x_label and y_label Text objects (empty VGroup if no labels).
    """
    axes = Axes(
        x_range=x_range,
        y_range=y_range,
        width=width,
        height=height,
        axis_config=dict(
            stroke_color=axis_color,
            stroke_width=1.5,
            include_tip=False,
        ),
    )

    labels = VGroup()
    if x_label:
        xl = pp_label(x_label, font_size=18, color=TEXT_SECONDARY)
        xl.next_to(axes.x_axis, DOWN, buff=0.3)
        labels.add(xl)
    if y_label:
        yl = pp_label(y_label, font_size=18, color=TEXT_SECONDARY)
        yl.next_to(axes.y_axis, LEFT, buff=0.3)
        yl.rotate(PI / 2)
        labels.add(yl)

    return axes, labels


# ─── Curve Builders ──────────────────────────────────────────

def sigmoid_curve(
    axes: Axes,
    midpoint: float = 50,
    steepness: float = 0.1,
    floor: float = 0.0,
    ceiling: float = 1.0,
    color: str = AMBER,
    stroke_width: float = 3,
) -> VMobject:
    """Sigmoid (logistic) curve on axes.

    f(x) = floor + (ceiling - floor) / (1 + exp(-steepness * (x - midpoint)))
    """
    def fn(x):
        return floor + (ceiling - floor) / (1 + np.exp(-steepness * (x - midpoint)))

    return axes.get_graph(fn, color=color).set_stroke(width=stroke_width)


def plateau_then_drop(
    axes: Axes,
    plateau_end: float = 60,
    drop_midpoint: float = 75,
    drop_steepness: float = 0.15,
    plateau_value: float = 0.9,
    final_value: float = 0.05,
    color: str = NEGATIVE,
    stroke_width: float = 3,
) -> VMobject:
    """Curve that holds at plateau_value then drops — for test loss in grokking."""
    def fn(x):
        drop = (plateau_value - final_value) / (
            1 + np.exp(-drop_steepness * (x - drop_midpoint))
        )
        return plateau_value - drop

    return axes.get_graph(fn, color=color).set_stroke(width=stroke_width)


def dual_curve_pair(
    axes: Axes,
    train_fn,
    val_fn,
    train_color: str = AMBER,
    val_color: str = LAVENDER,
    train_label: str = "Train",
    val_label: str = "Val",
    stroke_width: float = 3,
) -> tuple[VMobject, VMobject, VGroup]:
    """Two curves on the same axes with a legend.

    Args:
        train_fn, val_fn: callables (x) -> y

    Returns (train_curve, val_curve, legend_group).
    """
    tc = axes.get_graph(train_fn, color=train_color).set_stroke(width=stroke_width)
    vc = axes.get_graph(val_fn, color=val_color).set_stroke(width=stroke_width)

    # Legend
    legend = VGroup()
    for label_text, color in [(train_label, train_color), (val_label, val_color)]:
        swatch = Line(ORIGIN, RIGHT * 0.4, stroke_color=color, stroke_width=3)
        lbl = pp_label(label_text, font_size=16, color=color)
        row = VGroup(swatch, lbl).arrange(RIGHT, buff=0.12)
        legend.add(row)
    legend.arrange(DOWN, buff=0.15, aligned_edge=LEFT)
    legend.next_to(axes, UR, buff=0.2)

    return tc, vc, legend


# ─── Threshold / Annotation Lines ────────────────────────────

def threshold_line(
    axes: Axes,
    y_value: float,
    color: str = "#FFD700",
    label: str = "",
    dash: bool = True,
) -> VGroup:
    """Horizontal line at a y-value with optional label.

    Returns VGroup with [0] line, [1] label (may be empty).
    """
    x_min, x_max = axes.x_range[0], axes.x_range[1]
    left = axes.c2p(x_min, y_value)
    right = axes.c2p(x_max, y_value)

    line = DashedLine(left, right, color=color, stroke_width=1.5) if dash else \
        Line(left, right, stroke_color=color, stroke_width=1.5)

    lbl = VGroup()
    if label:
        lbl = pp_label(label, font_size=14, color=color)
        lbl.next_to(line, RIGHT, buff=0.1)

    return VGroup(line, lbl)


def epoch_marker(
    axes: Axes,
    x_value: float,
    color: str = TEXT_MUTED,
    label: str = "",
    dash: bool = True,
) -> VGroup:
    """Vertical dashed line at an x-value (e.g., training epoch marker).

    Returns VGroup with [0] line, [1] label.
    """
    y_min, y_max = axes.y_range[0], axes.y_range[1]
    bottom = axes.c2p(x_value, y_min)
    top = axes.c2p(x_value, y_max)

    line = DashedLine(bottom, top, color=color, stroke_width=1.5) if dash else \
        Line(bottom, top, stroke_color=color, stroke_width=1.5)

    lbl = VGroup()
    if label:
        lbl = pp_label(label, font_size=14, color=color)
        lbl.next_to(line, UP, buff=0.1)

    return VGroup(line, lbl)


# ─── Regime Band ─────────────────────────────────────────────

def regime_band(
    axes: Axes,
    x_start: float,
    x_end: float,
    color: str = NEGATIVE,
    opacity: float = 0.15,
    label: str = "",
) -> VGroup:
    """Shaded vertical band on axes highlighting a regime.

    Returns VGroup with [0] band_polygon, [1] label.
    """
    y_min, y_max = axes.y_range[0], axes.y_range[1]
    bl = axes.c2p(x_start, y_min)
    br = axes.c2p(x_end, y_min)
    tr = axes.c2p(x_end, y_max)
    tl = axes.c2p(x_start, y_max)

    band = Polygon(bl, br, tr, tl)
    band.set_fill(color, opacity)
    band.set_stroke(color, 1, opacity=0.3)

    lbl = VGroup()
    if label:
        lbl = pp_label(label, font_size=16, color=color)
        lbl.move_to(band.get_center())

    return VGroup(band, lbl)
