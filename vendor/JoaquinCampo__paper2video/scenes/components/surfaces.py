"""
3D surface and parametric surface components.

These bring the "spatial metaphor" principle to life — concepts as
surfaces, landscapes, and topographies rather than labeled boxes.
"""

from manimlib import *
import numpy as np
from components.brand import (
    BG_DEEP, STROKE_DIM, AMBER, LAVENDER, TEXT_PRIMARY, pp_label,
)


# ─── Parametric Surface (2D projected) ───────────────────────

def parametric_mesh_2d(
    fn,
    u_range: tuple[float, float] = (0, 1),
    v_range: tuple[float, float] = (0, 1),
    n_u: int = 12,
    n_v: int = 12,
    h_color: str = "#4A90D9",
    v_color: str = "#6BAFD9",
    stroke_width: float = 1.5,
    h_opacity: float = 0.7,
    v_opacity: float = 0.5,
) -> VGroup:
    """2D projected wireframe mesh of a parametric surface.

    Args:
        fn: callable(u, v) -> np.array([x, y, 0])
            Maps (u, v) in respective ranges to screen coordinates.

    Returns VGroup of VMobject curves (horizontals first, then verticals).
    """
    curves = VGroup()

    # Horizontal curves (constant u)
    for i in range(n_u):
        u = u_range[0] + (u_range[1] - u_range[0]) * i / (n_u - 1)
        pts = [
            fn(u, v_range[0] + (v_range[1] - v_range[0]) * j / (n_v - 1))
            for j in range(n_v)
        ]
        curve = VMobject(
            stroke_color=h_color, stroke_width=stroke_width, stroke_opacity=h_opacity,
        )
        curve.set_points_smoothly(pts)
        curves.add(curve)

    # Vertical curves (constant v)
    for j in range(n_v):
        v = v_range[0] + (v_range[1] - v_range[0]) * j / (n_v - 1)
        pts = [
            fn(u_range[0] + (u_range[1] - u_range[0]) * i / (n_u - 1), v)
            for i in range(n_u)
        ]
        curve = VMobject(
            stroke_color=v_color, stroke_width=stroke_width, stroke_opacity=v_opacity,
        )
        curve.set_points_smoothly(pts)
        curves.add(curve)

    return curves


def loss_landscape(
    center: np.ndarray = ORIGIN,
    width: float = 6.0,
    height: float = 4.0,
    n_grid: int = 15,
    fn=None,
    colormap: list[str] | None = None,
) -> VGroup:
    """2D loss/energy landscape with color-coded contours.

    Creates a topographic-style mesh where height = function value,
    rendered as a 2D projection with color encoding magnitude.

    Args:
        fn: callable(x, y) -> z (height). Defaults to a double-well.
        colormap: list of colors for value interpolation.
            Defaults to rainbow [BLUE, GREEN, YELLOW, RED].

    Returns VGroup of colored VMobject curves.
    """
    if fn is None:
        def fn(x, y):
            return 0.5 * ((x ** 2 - 1) ** 2 + y ** 2)

    if colormap is None:
        colormap = [BLUE_E, GREEN_E, YELLOW_E, RED_E]

    # Sample the function to get range
    xs = np.linspace(-1, 1, n_grid)
    ys = np.linspace(-1, 1, n_grid)
    zs = np.array([[fn(x, y) for x in xs] for y in ys])
    z_min, z_max = zs.min(), zs.max()

    def value_to_color(z):
        t = (z - z_min) / max(z_max - z_min, 1e-8)
        t = np.clip(t, 0, 1)
        n = len(colormap) - 1
        idx = min(int(t * n), n - 1)
        local_t = t * n - idx
        return interpolate_color(colormap[idx], colormap[idx + 1], local_t)

    curves = VGroup()
    hw, hh = width / 2, height / 2

    def to_screen(x_norm, y_norm):
        z = fn(x_norm, y_norm)
        sx = center[0] + x_norm * hw
        sy = center[1] + y_norm * hh * 0.6 + z * hh * 0.25
        return np.array([sx, sy, 0])

    # Horizontal curves (constant y)
    for i, y_norm in enumerate(ys):
        pts = [to_screen(x_norm, y_norm) for x_norm in xs]
        z_avg = np.mean([fn(x, y_norm) for x in xs])
        color = value_to_color(z_avg)
        curve = VMobject(stroke_color=color, stroke_width=1.5, stroke_opacity=0.7)
        curve.set_points_smoothly(pts)
        curves.add(curve)

    # Vertical curves (constant x) — adds the grid depth effect
    for j, x_norm in enumerate(xs):
        pts = [to_screen(x_norm, y_norm) for y_norm in ys]
        z_avg = np.mean([fn(x_norm, y) for y in ys])
        color = value_to_color(z_avg)
        curve = VMobject(stroke_color=color, stroke_width=1.0, stroke_opacity=0.4)
        curve.set_points_smoothly(pts)
        curves.add(curve)

    return curves


# ─── 3D Projected Surface ───────────────────────────────────

def surface_plot_3d(
    fn,
    x_range: tuple[float, float] = (-1.5, 1.5),
    y_range: tuple[float, float] = (-1.5, 1.5),
    n_lines: int = 22,
    n_pts_per_curve: int = 60,
    center: np.ndarray = ORIGIN,
    width: float = 10.0,
    height: float = 6.0,
    azimuth: float = 30.0,
    elevation: float = 25.0,
    colormap: list[str] | None = None,
    front_stroke: float = 2.0,
    back_stroke: float = 0.6,
    front_opacity: float = 0.85,
    back_opacity: float = 0.25,
) -> VGroup:
    """3D surface with isometric projection and depth-sorted rendering.

    Uses proper rotation-based projection with depth cues:
    back curves are thinner and more transparent than front curves,
    creating a convincing 3D appearance.

    Args:
        fn: callable(x, y) -> z (height value)
        azimuth: horizontal rotation angle (degrees)
        elevation: vertical tilt angle (degrees)
        front_stroke/back_stroke: stroke width gradient for depth
        front_opacity/back_opacity: opacity gradient for depth

    Returns VGroup of curves sorted back-to-front.
    """
    if colormap is None:
        colormap = [BLUE_E, GREEN_E, YELLOW_E, RED_E]

    az = np.radians(azimuth)
    el = np.radians(elevation)

    def project(x, y, z):
        """Isometric-style 3D to 2D projection."""
        sx = x * np.cos(az) - y * np.sin(az)
        sy = z * np.cos(el) + (x * np.sin(az) + y * np.cos(az)) * np.sin(el)
        return sx, sy

    # Sample function on grid to find z range
    xs = np.linspace(x_range[0], x_range[1], n_lines)
    ys = np.linspace(y_range[0], y_range[1], n_lines)
    zz = np.array([[fn(x, y) for x in xs] for y in ys])
    z_min, z_max = zz.min(), zz.max()

    def z_to_color(z):
        t = (z - z_min) / max(z_max - z_min, 1e-8)
        t = np.clip(t, 0, 1)
        n = len(colormap) - 1
        idx = min(int(t * n), n - 1)
        lt = t * n - idx
        return interpolate_color(colormap[idx], colormap[idx + 1], lt)

    # Project all grid points to find screen bounding box
    all_sx, all_sy = [], []
    for x in xs:
        for y in ys:
            z = fn(x, y)
            sx, sy = project(x, y, z)
            all_sx.append(sx)
            all_sy.append(sy)

    sx_min, sx_max = min(all_sx), max(all_sx)
    sy_min, sy_max = min(all_sy), max(all_sy)
    sx_span = max(sx_max - sx_min, 1e-8)
    sy_span = max(sy_max - sy_min, 1e-8)

    def to_screen(x, y, z):
        sx, sy = project(x, y, z)
        nx = (sx - sx_min) / sx_span - 0.5
        ny = (sy - sy_min) / sy_span - 0.5
        return np.array([center[0] + nx * width, center[1] + ny * height, 0])

    # Build curves with depth sorting and per-segment coloring
    curve_data = []  # (depth_value, curve_vgroup)
    n_segments = 10  # segments per curve for per-point color gradient

    xs_fine = np.linspace(x_range[0], x_range[1], n_pts_per_curve)
    ys_fine = np.linspace(y_range[0], y_range[1], n_pts_per_curve)

    def _build_segmented_curve(pts, z_vals, sw, op):
        """Split a curve into colored segments for per-point color variation."""
        group = VGroup()
        n = len(pts)
        seg_len = max(n // n_segments, 3)

        for k in range(0, n - 1, seg_len):
            end = min(k + seg_len + 1, n)
            seg_pts = pts[k:end]
            if len(seg_pts) < 2:
                continue
            seg_z = z_vals[k:end]
            color = z_to_color(np.mean(seg_z))
            seg = VMobject(stroke_color=color, stroke_width=sw, stroke_opacity=op)
            if len(seg_pts) >= 4:
                seg.set_points_smoothly(seg_pts)
            else:
                seg.set_points_as_corners(seg_pts)
            group.add(seg)

        return group

    # V-curves: constant y, sweep x (the "horizontal" ribs)
    for i, y_val in enumerate(ys):
        depth = i / max(len(ys) - 1, 1)  # 0=back, 1=front
        pts = []
        z_vals = []
        for x in xs_fine:
            z = fn(x, y_val)
            pts.append(to_screen(x, y_val, z))
            z_vals.append(z)

        sw = back_stroke + (front_stroke - back_stroke) * depth
        op = back_opacity + (front_opacity - back_opacity) * depth

        curve_group = _build_segmented_curve(pts, z_vals, sw, op)
        curve_data.append((depth, curve_group))

    # U-curves: constant x, sweep y (the "vertical" ribs for grid mesh)
    for j, x_val in enumerate(xs):
        depth = 0.5
        pts = []
        z_vals = []
        for y in ys_fine:
            z = fn(x_val, y)
            pts.append(to_screen(x_val, y, z))
            z_vals.append(z)

        # U-curves slightly thinner/more transparent for mesh layering
        sw = (back_stroke + front_stroke) * 0.45
        op = (back_opacity + front_opacity) * 0.45

        curve_group = _build_segmented_curve(pts, z_vals, sw, op)
        curve_data.append((depth - 0.01, curve_group))

    # Sort back-to-front
    curve_data.sort(key=lambda x: x[0])

    return VGroup(*(c for _, c in curve_data))


def surface_gd_path_3d(
    fn,
    path_xy: list[tuple[float, float]],
    x_range: tuple[float, float] = (-1.5, 1.5),
    y_range: tuple[float, float] = (-1.5, 1.5),
    center: np.ndarray = ORIGIN,
    width: float = 10.0,
    height: float = 6.0,
    azimuth: float = 30.0,
    elevation: float = 25.0,
    color: str = AMBER,
    ball_color: str | None = None,
    ball_radius: float = 0.12,
    stroke_width: float = 3.0,
) -> tuple[VMobject, Dot, list[np.ndarray]]:
    """Gradient descent path projected onto a 3D surface.

    Args:
        fn: the surface function z = fn(x, y)
        path_xy: list of (x, y) waypoints in world coords
        Other params must match the surface_plot_3d call.

    Returns (path_mobject, ball, screen_points).
    """
    if ball_color is None:
        ball_color = color

    az = np.radians(azimuth)
    el = np.radians(elevation)

    def project(x, y, z):
        sx = x * np.cos(az) - y * np.sin(az)
        sy = z * np.cos(el) + (x * np.sin(az) + y * np.cos(az)) * np.sin(el)
        return sx, sy

    # Compute same bounding box as surface_plot_3d
    n_sample = 22
    xs = np.linspace(x_range[0], x_range[1], n_sample)
    ys = np.linspace(y_range[0], y_range[1], n_sample)
    all_sx, all_sy = [], []
    for x in xs:
        for y in ys:
            z = fn(x, y)
            sx, sy = project(x, y, z)
            all_sx.append(sx)
            all_sy.append(sy)

    sx_min, sx_max = min(all_sx), max(all_sx)
    sy_min, sy_max = min(all_sy), max(all_sy)
    sx_span = max(sx_max - sx_min, 1e-8)
    sy_span = max(sy_max - sy_min, 1e-8)

    def to_screen(x, y, z):
        sx, sy = project(x, y, z)
        nx = (sx - sx_min) / sx_span - 0.5
        ny = (sy - sy_min) / sy_span - 0.5
        return np.array([center[0] + nx * width, center[1] + ny * height, 0])

    # Interpolate path for smoothness
    screen_pts = []
    for wx, wy in path_xy:
        wz = fn(wx, wy) + 0.02  # slightly above surface
        screen_pts.append(to_screen(wx, wy, wz))

    path = VMobject(stroke_color=color, stroke_width=stroke_width)
    path.set_points_smoothly(screen_pts)
    path = DashedVMobject(path, num_dashes=20)

    ball = Dot(radius=ball_radius, color=ball_color, fill_opacity=0.95)
    ball.move_to(screen_pts[0])

    return path, ball, screen_pts


# ─── Gradient Descent Path ───────────────────────────────────

def gradient_descent_path(
    points: list[np.ndarray],
    color: str = AMBER,
    ball_color: str | None = None,
    ball_radius: float = 0.1,
    dash: bool = True,
    num_dashes: int = 20,
) -> tuple[VMobject, Dot]:
    """Optimization path with a gradient descent ball.

    Args:
        points: list of positions the path passes through.

    Returns (path_mobject, ball) — animate ball with MoveAlongPath.
    """
    if ball_color is None:
        ball_color = color

    path = VMobject(stroke_color=color, stroke_width=2.5)
    path.set_points_smoothly(points)

    if dash:
        path = DashedVMobject(path, num_dashes=num_dashes)

    ball = Dot(radius=ball_radius, color=ball_color, fill_opacity=0.9)
    ball.move_to(points[0])

    return path, ball


# ─── Contour Plot ────────────────────────────────────────────

def contour_lines(
    fn,
    x_range: tuple[float, float] = (-2, 2),
    y_range: tuple[float, float] = (-2, 2),
    levels: list[float] | None = None,
    n_levels: int = 8,
    n_points: int = 100,
    center: np.ndarray = ORIGIN,
    width: float = 6.0,
    height: float = 6.0,
    colormap: list[str] | None = None,
    stroke_width: float = 1.5,
) -> VGroup:
    """Contour lines of a 2D scalar field.

    Uses marching-squares-lite: samples fn on a grid and draws
    interpolated contour curves at specified levels.

    Args:
        fn: callable(x, y) -> scalar
        levels: explicit contour levels. If None, auto-spaced.

    Returns VGroup of VMobject contour curves.
    """
    if colormap is None:
        colormap = [BLUE_D, TEAL, GREEN, YELLOW, RED]

    # Sample
    xs = np.linspace(x_range[0], x_range[1], n_points)
    ys = np.linspace(y_range[0], y_range[1], n_points)
    zz = np.array([[fn(x, y) for x in xs] for y in ys])

    if levels is None:
        z_min, z_max = zz.min(), zz.max()
        levels = np.linspace(z_min, z_max, n_levels + 2)[1:-1].tolist()

    hw, hh = width / 2, height / 2
    curves = VGroup()

    for level in levels:
        # Find contour points via simple threshold crossings on rows
        t = (level - zz.min()) / max(zz.max() - zz.min(), 1e-8)
        t = np.clip(t, 0, 1)
        n_c = len(colormap) - 1
        idx = min(int(t * n_c), n_c - 1)
        local_t = t * n_c - idx
        color = interpolate_color(colormap[idx], colormap[idx + 1], local_t)

        # Simple row-scan for contour fragments
        for i in range(len(ys)):
            row = zz[i]
            crossings = []
            for j in range(len(xs) - 1):
                if (row[j] <= level < row[j + 1]) or (row[j] >= level > row[j + 1]):
                    # Linear interpolation for crossing x
                    frac = (level - row[j]) / (row[j + 1] - row[j] + 1e-12)
                    x_cross = xs[j] + frac * (xs[j + 1] - xs[j])
                    sx = center[0] + (x_cross - x_range[0]) / (x_range[1] - x_range[0]) * width - hw
                    sy = center[1] + (ys[i] - y_range[0]) / (y_range[1] - y_range[0]) * height - hh
                    crossings.append(np.array([sx, sy, 0]))

            if len(crossings) >= 2:
                seg = VMobject(
                    stroke_color=color, stroke_width=stroke_width, stroke_opacity=0.6,
                )
                seg.set_points_as_corners(crossings)
                curves.add(seg)

    return curves


# ─── Color-Mapped Value Surface ──────────────────────────────

def value_to_color_fn(
    colormap: list[str] | None = None,
):
    """Returns a callable(value, vmin, vmax) -> color string.

    Default colormap: blue → green → yellow → red (3b1b style).
    """
    if colormap is None:
        colormap = [BLUE_E, GREEN_E, YELLOW_E, RED_E]

    def mapper(value, vmin=0.0, vmax=1.0):
        t = (value - vmin) / max(vmax - vmin, 1e-8)
        t = np.clip(t, 0, 1)
        n = len(colormap) - 1
        idx = min(int(t * n), n - 1)
        local_t = t * n - idx
        return interpolate_color(colormap[idx], colormap[idx + 1], local_t)

    return mapper
