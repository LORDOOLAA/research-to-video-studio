"""
ML-specific visual components — neural networks, weight matrices,
attention arcs, embedding vectors, training curves.
"""

from manimlib import *
import numpy as np
from components.brand import (
    BG_DEEP, BG_SURFACE, STROKE_DIM, TEXT_PRIMARY, TEXT_SECONDARY,
    AMBER, AMBER_LIGHT, AMBER_DARK, LAVENDER, POSITIVE, NEGATIVE,
    pp_label,
)


# ─── Neural Network ──────────────────────────────────────────

def neural_net_layer(
    n_neurons: int,
    radius: float = 0.1,
    spacing: float = 0.35,
    color: str = TEXT_PRIMARY,
) -> VGroup:
    """Vertical column of dots representing one layer."""
    dots = VGroup()
    for i in range(n_neurons):
        dot = Dot(radius=radius, color=color)
        dots.add(dot)
    dots.arrange(DOWN, buff=spacing - 2 * radius)
    return dots


def neural_net(
    layer_sizes: list[int],
    layer_spacing: float = 1.8,
    neuron_radius: float = 0.1,
    neuron_spacing: float = 0.35,
    neuron_color: str = TEXT_PRIMARY,
    connection_color: str = STROKE_DIM,
    connection_opacity: float = 0.3,
) -> tuple[VGroup, VGroup]:
    """Multi-layer neural network diagram.

    Args:
        layer_sizes: e.g. [4, 6, 6, 4] for a 4-layer network

    Returns (layers, connections) where:
        layers: VGroup of VGroup[Dot] per layer
        connections: VGroup of Lines between adjacent layers
    """
    layers = VGroup()
    for n in layer_sizes:
        layer = neural_net_layer(n, neuron_radius, neuron_spacing, neuron_color)
        layers.add(layer)
    layers.arrange(RIGHT, buff=layer_spacing - 2 * neuron_radius)

    connections = VGroup()
    for i in range(len(layers) - 1):
        for n1 in layers[i]:
            for n2 in layers[i + 1]:
                line = Line(
                    n1.get_center(), n2.get_center(),
                    stroke_color=connection_color,
                    stroke_width=1,
                    stroke_opacity=connection_opacity,
                )
                connections.add(line)

    return layers, connections


def neural_net_compact(
    layer_sizes: list[int] = [4, 8, 4],
    width: float = 2.0,
    height: float = 1.5,
    neuron_color: str = TEXT_PRIMARY,
    connection_color: str = STROKE_DIM,
) -> VGroup:
    """Compact neural net icon that fits in a small space."""
    layers, connections = neural_net(
        layer_sizes,
        layer_spacing=width / (len(layer_sizes) - 1),
        neuron_radius=0.04,
        neuron_spacing=height / max(layer_sizes),
        neuron_color=neuron_color,
        connection_color=connection_color,
        connection_opacity=0.2,
    )
    group = VGroup(connections, layers)
    group.set_height(height)
    return group


# ─── Weight Matrix Heatmap ───────────────────────────────────

def weight_matrix(
    values: np.ndarray,
    cell_size: float = 0.35,
    pos_color: str = "#4A90D9",
    neg_color: str = NEGATIVE,
    zero_color: str = BG_SURFACE,
) -> VGroup:
    """Colored grid representing a weight matrix.

    Args:
        values: 2D numpy array of weights (will be normalized to [-1, 1])
        cell_size: size of each cell
        pos_color, neg_color: diverging color endpoints

    Returns VGroup of Square cells.
    """
    rows, cols = values.shape
    max_abs = max(abs(values.min()), abs(values.max()), 1e-8)
    normalized = values / max_abs  # -1 to 1

    grid = VGroup()
    for r in range(rows):
        for c in range(cols):
            cell = Square(side_length=cell_size)
            v = normalized[r, c]
            if v >= 0:
                color = interpolate_color(zero_color, pos_color, v)
            else:
                color = interpolate_color(zero_color, neg_color, -v)
            cell.set_fill(color, 0.85)
            cell.set_stroke(STROKE_DIM, 0.5)
            cell.shift(RIGHT * c * cell_size + DOWN * r * cell_size)
            grid.add(cell)

    grid.center()
    return grid


# ─── Embedding Vector ────────────────────────────────────────

def embedding_vector(
    values: np.ndarray,
    cell_width: float = 0.3,
    cell_height: float = 0.25,
    color_map: tuple[str, str] = ("#4A90D9", AMBER_LIGHT),
) -> VGroup:
    """Single column vector colored by magnitude.

    Returns VGroup of Rectangle cells arranged vertically.
    """
    max_abs = max(abs(values.min()), abs(values.max()), 1e-8)

    cells = VGroup()
    for v in values:
        cell = Rectangle(width=cell_width, height=cell_height)
        frac = abs(v) / max_abs
        color = interpolate_color(BG_SURFACE, color_map[0] if v >= 0 else color_map[1], frac)
        cell.set_fill(color, 0.8)
        cell.set_stroke(STROKE_DIM, 0.5)
        cells.add(cell)

    cells.arrange(DOWN, buff=0)
    return cells


# ─── Attention Arcs ──────────────────────────────────────────

def attention_arc(
    source_point: np.ndarray,
    target_point: np.ndarray,
    weight: float = 1.0,
    color: str = AMBER,
    max_width: float = 3.0,
    arc_height: float = 1.0,
) -> VMobject:
    """Curved arc between two points, styled by attention weight.

    Higher weight = thicker, more opaque arc.
    """
    mid = (source_point + target_point) / 2 + UP * arc_height * weight
    arc = VMobject()
    arc.set_points_smoothly([source_point, mid, target_point])
    arc.set_stroke(
        color=color,
        width=max(0.5, max_width * weight),
        opacity=0.3 + 0.7 * weight,
    )
    return arc


def attention_pattern(
    source_positions: list[np.ndarray],
    target_positions: list[np.ndarray],
    weights: np.ndarray,
    color: str = AMBER,
    arc_height: float = 1.0,
    threshold: float = 0.1,
) -> VGroup:
    """Full attention pattern: arcs from each source to each target.

    Args:
        weights: 2D array [n_sources, n_targets]
        threshold: minimum weight to show arc (avoids clutter)

    Returns VGroup of attention_arc VMobjects.
    """
    arcs = VGroup()
    for i, src in enumerate(source_positions):
        for j, tgt in enumerate(target_positions):
            w = weights[i, j]
            if w >= threshold:
                arc = attention_arc(src, tgt, w, color, arc_height=arc_height)
                arcs.add(arc)
    return arcs


# ─── Token Row ───────────────────────────────────────────────

def token_row(
    tokens: list[str],
    colors: list[str] | None = None,
    font_size: int = 20,
    box_width: float = 0.8,
    box_height: float = 0.45,
    spacing: float = 0.08,
) -> tuple[VGroup, list[np.ndarray]]:
    """Row of tokens with colored background boxes.

    Returns (group, centers) where centers is a list of center points
    for connecting attention arcs etc.
    """
    if colors is None:
        colors = [BG_SURFACE] * len(tokens)

    group = VGroup()
    centers = []
    for text, color in zip(tokens, colors):
        box = RoundedRectangle(
            width=box_width, height=box_height, corner_radius=0.06,
        )
        box.set_fill(color, 0.3)
        box.set_stroke(color, 1.5)
        label = pp_label(text, font_size=font_size, color=TEXT_PRIMARY)
        label.move_to(box)
        group.add(VGroup(box, label))

    group.arrange(RIGHT, buff=spacing)
    centers = [item.get_center() for item in group]
    return group, centers


# ─── Training Curves (pre-composed) ─────────────────────────

def training_dashboard(
    train_fn,
    val_fn,
    x_range: tuple = (0, 10000, 2000),
    y_range: tuple = (0, 1.0, 0.25),
    x_label: str = "Training Steps",
    y_label: str = "Accuracy",
    train_color: str = AMBER,
    val_color: str = LAVENDER,
) -> tuple[VGroup, dict]:
    """Complete training curve dashboard: axes + dual curves + legend.

    Returns (group, parts) where parts has:
        {"axes": Axes, "train_curve": VMobject, "val_curve": VMobject,
         "legend": VGroup, "labels": VGroup}
    """
    from components.curves import pp_axes, dual_curve_pair

    axes, labels = pp_axes(
        x_range=x_range, y_range=y_range,
        x_label=x_label, y_label=y_label,
        width=9.0, height=4.5,
    )

    tc, vc, legend = dual_curve_pair(
        axes, train_fn, val_fn,
        train_color=train_color, val_color=val_color,
        train_label="Train", val_label="Val",
    )

    group = VGroup(axes, labels, tc, vc, legend)
    parts = {
        "axes": axes,
        "train_curve": tc,
        "val_curve": vc,
        "legend": legend,
        "labels": labels,
    }
    return group, parts
