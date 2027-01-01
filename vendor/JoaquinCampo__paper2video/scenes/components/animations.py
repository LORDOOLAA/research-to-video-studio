"""
Animation helpers — entrance patterns, liveness updaters, transition moves.

These encode the cinematography principles as reusable animation builders,
so scenes get "draw don't pop", "liveness", and "layered timing" for free.
"""

from manimlib import *
import numpy as np
from components.brand import BG_DEEP


# ─── Entrance Animations ─────────────────────────────────────

def staggered_entrance(
    items: VGroup,
    animation_class=FadeIn,
    lag_ratio: float = 0.12,
    run_time: float = 1.5,
    **anim_kwargs,
) -> LaggedStart:
    """Staggered entrance for a group of items.

    Default: FadeIn with lag_ratio=0.12. Override animation_class
    for ShowCreation, GrowFromCenter, etc.
    """
    return LaggedStart(
        *(animation_class(item, **anim_kwargs) for item in items),
        lag_ratio=lag_ratio,
        run_time=run_time,
    )


def draw_pipeline(
    blocks: VGroup,
    arrows: VGroup,
    block_lag: float = 0.15,
    block_time: float = 1.5,
    arrow_time: float = 0.8,
) -> list:
    """Entrance animation for a pipeline: stagger blocks, then grow arrows.

    Returns list of animation calls to pass to scene.play() sequentially.
    """
    return [
        LaggedStart(
            *(FadeIn(b, scale=0.8) for b in blocks),
            lag_ratio=block_lag,
            run_time=block_time,
        ),
        LaggedStart(
            *(GrowArrow(a) for a in arrows),
            lag_ratio=0.2,
            run_time=arrow_time,
        ),
    ]


def trace_curve(
    curve: VMobject,
    run_time: float = 2.0,
) -> ShowCreation:
    """Draw a curve with ShowCreation (the 3b1b way — never FadeIn a line)."""
    return ShowCreation(curve, run_time=run_time)


# ─── Liveness Updaters ───────────────────────────────────────

def add_pulse(
    mobject: Mobject,
    amplitude: float = 0.15,
    frequency: float = 3.0,
    base_opacity: float = 0.85,
) -> None:
    """Attach a sine-based opacity pulse updater to any mobject.

    Call mobject.clear_updaters() when done.
    """
    mobject._pulse_t = 0.0

    def _pulse(m, dt):
        m._pulse_t += dt
        m.set_opacity(base_opacity + amplitude * np.sin(m._pulse_t * frequency))

    mobject.add_updater(_pulse)


def add_stroke_pulse(
    mobject: VMobject,
    min_width: float = 2.0,
    max_width: float = 4.0,
    frequency: float = 2.5,
) -> None:
    """Attach a stroke-width oscillation updater (great for curves/paths)."""
    mobject._stroke_t = 0.0

    def _stroke_pulse(m, dt):
        m._stroke_t += dt
        mid = (min_width + max_width) / 2
        amp = (max_width - min_width) / 2
        m.set_stroke(width=mid + amp * np.sin(m._stroke_t * frequency))

    mobject.add_updater(_stroke_pulse)


def add_gentle_bob(
    mobject: Mobject,
    amplitude: float = 0.05,
    frequency: float = 1.5,
) -> None:
    """Gentle vertical bobbing — keeps objects alive during waits."""
    mobject._bob_t = 0.0
    mobject._bob_origin = mobject.get_center().copy()

    def _bob(m, dt):
        m._bob_t += dt
        offset = UP * amplitude * np.sin(m._bob_t * frequency * TAU)
        m.move_to(m._bob_origin + offset)

    mobject.add_updater(_bob)


# ─── Transition Helpers ──────────────────────────────────────

def ghost_and_shrink(
    mobject: Mobject,
    target_corner=UL,
    scale: float = 0.4,
    opacity: float = 0.2,
    buff: float = 0.4,
    run_time: float = 1.5,
) -> AnimationGroup:
    """Fade a mobject to ghost opacity and shrink to corner.

    Standard continuity move: previous scene's key visual becomes
    a ghost anchor in the corner.
    """
    return AnimationGroup(
        mobject.animate.set_opacity(opacity).scale(scale).to_corner(target_corner, buff=buff),
        run_time=run_time,
    )


def cross_out(
    mobject: Mobject,
    color: str = "#C75D4A",
    stroke_width: float = 5,
    padding: float = 0.1,
) -> tuple[VGroup, ShowCreation]:
    """Red X cross over a mobject.

    Returns (cross_group, animation).
    """
    w = mobject.get_width() / 2 + padding
    h = mobject.get_height() / 2 + padding
    center = mobject.get_center()

    cross = VGroup(
        Line(center + np.array([-w, -h, 0]), center + np.array([w, h, 0])),
        Line(center + np.array([-w, h, 0]), center + np.array([w, -h, 0])),
    )
    cross.set_stroke(color, stroke_width)

    return cross, ShowCreation(cross, run_time=0.6)


def camera_zoom(
    scene: Scene,
    target: Mobject | np.ndarray | None = None,
    scale: float = 0.85,
    run_time: float = 1.5,
) -> Animation:
    """Zoom camera toward a target or point.

    If target is a Mobject, zooms toward its center.
    If None, zooms toward ORIGIN.
    """
    if target is None:
        point = ORIGIN
    elif isinstance(target, Mobject):
        point = target.get_center()
    else:
        point = target

    return scene.frame.animate.scale(scale).move_to(point)


# ─── Counter with ValueTracker ───────────────────────────────

def animated_counter(
    initial: float = 0,
    font_size: int = 22,
    color: str = "#F0E6D8",
    suffix: str = "%",
    num_decimal_places: int = 1,
) -> tuple[ValueTracker, DecimalNumber, callable]:
    """ValueTracker-driven counter display.

    Returns (tracker, display, cleanup_fn).
    Call cleanup_fn() after animation to remove the updater.
    """
    tracker = ValueTracker(initial)
    display = DecimalNumber(
        initial, num_decimal_places=num_decimal_places,
        font_size=font_size, color=color,
    )
    display.set_backstroke(BG_DEEP, 3)

    def _update(m):
        m.set_value(tracker.get_value())

    display.add_updater(_update)

    def cleanup():
        display.clear_updaters()

    return tracker, display, cleanup
