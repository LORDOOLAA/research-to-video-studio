"""
Architectural block components — titled containers, pipeline stages, cards.

These replace the "labeled box on black void" anti-pattern with richer,
brand-compliant building blocks.
"""

from manimlib import *
import numpy as np
from components.brand import (
    BG_SURFACE, BG_ELEVATED, STROKE_DIM, TEXT_PRIMARY, TEXT_SECONDARY,
    BG_DEEP, AMBER, AMBER_LIGHT, AMBER_DARK, NEGATIVE, pp_text, pp_label,
)


# ─── Architecture Block ──────────────────────────────────────

def arch_block(
    title: str,
    subtitle: str = "",
    width: float = 2.8,
    height: float = 1.8,
    accent_color: str = AMBER,
    fill_color: str = BG_SURFACE,
    fill_opacity: float = 0.9,
) -> VGroup:
    """Titled container with accent top edge — the standard architecture unit.

    Returns VGroup with submobjects:
        [0] body  — RoundedRectangle
        [1] accent_bar — top edge Line
        [2] title_text — Text
        [3] subtitle_text — Text (empty if no subtitle)

    The block is designed to hold child content via .add() or by positioning
    children relative to body.get_center().
    """
    body = RoundedRectangle(
        width=width, height=height, corner_radius=0.12,
    )
    body.set_fill(fill_color, fill_opacity)
    body.set_stroke(accent_color, 1.5, opacity=0.6)

    # Accent bar at top
    accent_bar = Line(
        body.get_corner(UL) + RIGHT * 0.12,
        body.get_corner(UR) + LEFT * 0.12,
        stroke_color=accent_color,
        stroke_width=3,
    )

    title_text = pp_text(title, font_size=22, color=TEXT_PRIMARY, weight="BOLD")
    title_text.next_to(accent_bar, DOWN, buff=0.18)

    subtitle_text = pp_label(subtitle, font_size=16, color=TEXT_SECONDARY)
    if subtitle:
        subtitle_text.next_to(title_text, DOWN, buff=0.08)
    else:
        subtitle_text.set_opacity(0)
        subtitle_text.move_to(title_text)

    group = VGroup(body, accent_bar, title_text, subtitle_text)
    return group


def arch_block_icon(
    title: str,
    accent_color: str = AMBER,
    size: float = 0.8,
) -> VGroup:
    """Compact icon version of an architecture block for pipeline diagrams.

    Returns VGroup with [0] body, [1] label.
    """
    body = RoundedRectangle(
        width=size * 1.6, height=size, corner_radius=0.06,
    )
    body.set_fill(BG_SURFACE, 0.85)
    body.set_stroke(accent_color, 1.5)

    label = pp_label(title, font_size=max(12, int(size * 16)), color=TEXT_PRIMARY)
    label.move_to(body)

    return VGroup(body, label)


# ─── Network Silhouette ──────────────────────────────────────

def network_silhouette(
    label: str = "",
    accent_color: str = AMBER,
    n_layers: int = 5,
    max_width: float = 1.6,
    layer_height: float = 0.3,
    layer_spacing: float = 0.5,
) -> VGroup:
    """Vertical stack of rectangles representing a neural network.

    Returns VGroup with [0] layers_group, [1] label_text.
    Layer widths form a diamond: narrow → wide → narrow.
    """
    widths = []
    mid = (n_layers - 1) / 2
    for i in range(n_layers):
        frac = 1.0 - abs(i - mid) / (mid + 0.5) * 0.6
        widths.append(max_width * frac)

    layers_group = VGroup()
    for i, w in enumerate(widths):
        rect = RoundedRectangle(
            width=w, height=layer_height, corner_radius=0.06,
        )
        rect.set_fill(BG_SURFACE, 0.85)
        rect.set_stroke(accent_color, 1.5)
        rect.shift(DOWN * i * layer_spacing)
        layers_group.add(rect)
    layers_group.center()

    label_text = pp_text(label, font_size=20, color=TEXT_PRIMARY) if label else VGroup()
    if label:
        label_text.next_to(layers_group, UP, buff=0.2)

    return VGroup(layers_group, label_text)


# ─── Key-Value Grid ──────────────────────────────────────────

def kv_pair(
    key: str, value: str,
    key_color: str = "#4CAF50",
    val_color: str = "#FFD700",
    box_width: float = 0.7,
    box_height: float = 0.5,
) -> VGroup:
    """Single key → value pair with colored boxes.

    Returns VGroup: [key_box, key_label, arrow, val_box, val_label].
    """
    key_box = RoundedRectangle(
        width=box_width, height=box_height, corner_radius=0.08,
    )
    key_box.set_stroke(key_color, 2)
    key_box.set_fill(key_color, 0.15)
    key_lbl = pp_label(key, font_size=18, color=key_color)
    key_lbl.move_to(key_box)

    arrow = Tex(R"\to", font_size=24, color=STROKE_DIM)

    val_box = RoundedRectangle(
        width=box_width, height=box_height, corner_radius=0.08,
    )
    val_box.set_stroke(val_color, 2)
    val_box.set_fill(val_color, 0.15)
    val_lbl = pp_label(value, font_size=18, color=val_color)
    val_lbl.move_to(val_box)

    group = VGroup(key_box, key_lbl, arrow, val_box, val_lbl)
    group.arrange(RIGHT, buff=0.12)
    return group


def kv_grid(
    pairs: list[tuple[str, str]],
    cols: int = 3,
    key_color: str = "#4CAF50",
    val_color: str = "#FFD700",
    h_buff: float = 0.4,
    v_buff: float = 0.35,
) -> VGroup:
    """Grid of key-value pairs arranged in rows.

    Args:
        pairs: list of (key, value) tuples
        cols: number of columns

    Returns VGroup of kv_pair groups.
    """
    items = [kv_pair(k, v, key_color, val_color) for k, v in pairs]
    rows = VGroup()
    for r_start in range(0, len(items), cols):
        row = VGroup(*items[r_start:r_start + cols])
        row.arrange(RIGHT, buff=h_buff)
        rows.add(row)
    rows.arrange(DOWN, buff=v_buff)
    return VGroup(*items)  # flat list for per-item animation


# ─── Bar Gauge ───────────────────────────────────────────────

def bar_gauge(
    width: float = 2.0,
    height: float = 0.3,
    accent_color: str = AMBER,
    bg_color: str = BG_ELEVATED,
) -> tuple[VGroup, dict]:
    """Horizontal progress bar gauge.

    Returns (group, parts) where parts is:
        {"bg": ..., "fill": ..., "fill_width": target_fill_width}
    The fill starts at width=0.01; animate with UpdateFromAlphaFunc.
    """
    bg = RoundedRectangle(
        width=width, height=height, corner_radius=0.06,
    )
    bg.set_fill(bg_color, 0.9)
    bg.set_stroke(STROKE_DIM, 1)

    fill_rect = Rectangle(width=0.01, height=height - 0.06)
    fill_rect.set_fill(accent_color, 0.85)
    fill_rect.set_stroke(width=0)
    fill_rect.align_to(bg, LEFT).shift(RIGHT * 0.04)

    group = VGroup(bg, fill_rect)
    parts = {
        "bg": bg,
        "fill": fill_rect,
        "fill_width": width - 0.08,
    }
    return group, parts


def animate_bar_fill(fill_rect, bg_rect, target_width: float):
    """Returns an UpdateFromAlphaFunc that grows fill_rect to target_width."""
    def updater(m, alpha):
        w = max(0.01, target_width * alpha)
        m.set_width(w, stretch=True)
        m.align_to(bg_rect, LEFT).shift(RIGHT * 0.04)
    return UpdateFromAlphaFunc(fill_rect, updater)


# ─── Scatter Plot ────────────────────────────────────────────

def labeled_scatter(
    xs: np.ndarray,
    ys: np.ndarray,
    labels: np.ndarray,
    colors: tuple[str, str] = (AMBER_LIGHT, "#AEA3DC"),
    corrupted: np.ndarray | None = None,
    dot_radius: float = 0.06,
    scale: float = 0.9,
) -> VGroup:
    """2D scatter plot with binary coloring and optional corruption markers.

    Args:
        xs, ys: coordinate arrays
        labels: binary array (0/1) for color assignment
        colors: (color_for_0, color_for_1)
        corrupted: optional binary array; corrupted points get NEGATIVE stroke
        dot_radius: radius per dot
        scale: spatial scale factor

    Returns VGroup of Dots.
    """
    group = VGroup()
    for i in range(len(xs)):
        color = colors[1] if labels[i] > 0.5 else colors[0]
        dot = Dot(
            point=np.array([xs[i] * scale, ys[i] * scale, 0]),
            radius=dot_radius,
            color=color,
        )
        if corrupted is not None and corrupted[i]:
            dot.set_stroke(NEGATIVE, 1.5)
        group.add(dot)
    return group
