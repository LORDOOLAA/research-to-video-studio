"""
Demo scene V6: Polish pass — dramatic surface, camera zoom, tighter layout.

V5→V6 changes:
- Surface function: gaussian peak + valley for maximum color contrast
- Camera zoom into surface during GD descent, zoom back out for transitions
- Tighter vertical layout — less dead space between equation and visuals
- u-curves slightly more visible for mesh grid effect

Run:
    cd manim && .venv/bin/manimgl ../scenes/demo_components.py ComponentDemo -w
"""

from manimlib import *
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from components.brand import (
    set_pp_background, pp_title, pp_text, pp_label, pp_tex,
    BG_DEEP, BG_SURFACE, AMBER, AMBER_LIGHT, AMBER_DARK,
    LAVENDER, LAVENDER_LIGHT, POSITIVE, NEGATIVE,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, STROKE_DIM,
)
from components.curves import pp_axes, sigmoid_curve, regime_band
from components.animations import (
    trace_curve, add_pulse, add_stroke_pulse, add_gentle_bob,
)
from components.surfaces import surface_plot_3d, surface_gd_path_3d
from components.math_visuals import colored_equation, equation_highlight
from components.ml_visuals import weight_matrix, embedding_vector


class ComponentDemo(Scene):
    """V6: Polished storytelling — dramatic surface, camera zoom, tight layout."""

    def construct(self):
        set_pp_background(self)

        # ═══════════════════════════════════════════════════
        # ACT 1: The Equation (0 → 2.5s)
        # ═══════════════════════════════════════════════════

        subtitle = pp_label(
            "Recommendation Scoring", font_size=22, color=TEXT_SECONDARY,
        )
        subtitle.to_edge(UP, buff=0.45)

        eq = colored_equation(
            r"s(u, c) = \sigma(u^T W c + b)",
            color_map={
                "u": "#4DB6AC",
                "W": AMBER,
                "c": POSITIVE,
                r"\sigma": LAVENDER,
            },
            font_size=52,
        )
        eq.next_to(subtitle, DOWN, buff=0.3)

        self.play(FadeIn(subtitle, shift=DOWN * 0.15), run_time=0.4)
        self.play(Write(eq), run_time=1.8)
        self.wait(0.3)
        # cumul = 2.5s

        # ═══════════════════════════════════════════════════
        # ACT 2: σ — The Scoring Landscape (2.5 → 10s)
        # ═══════════════════════════════════════════════════

        self.play(FadeOut(subtitle), run_time=0.2)
        eq_target = eq.generate_target()
        eq_target.scale(0.6).to_edge(UP, buff=0.15)
        self.play(MoveToTarget(eq), run_time=0.4)

        sigma_hl = equation_highlight(eq, r"\sigma", color=LAVENDER, buff=0.06)
        self.play(FadeIn(sigma_hl), run_time=0.2)

        # Dramatic surface function: tall gaussian peak + deep valley + ripples
        # This maximizes color range utilization
        surface_fn = lambda x, y: (
            1.2 * np.exp(-2.5 * ((x - 0.5)**2 + (y - 0.3)**2))     # tall peak
            - 0.9 * np.exp(-2.0 * ((x + 0.5)**2 + (y + 0.2)**2))   # deep valley
            + 0.25 * np.sin(3 * x) * np.cos(2.5 * y)               # ripples
        )

        # Surface positioned to fill frame below equation
        surf_center = DOWN * 0.5
        surf_w, surf_h = 12.5, 6.0
        surf_az, surf_el = 32.0, 22.0

        landscape = surface_plot_3d(
            surface_fn,
            x_range=(-1.8, 1.8),
            y_range=(-1.8, 1.8),
            n_lines=26,
            n_pts_per_curve=55,
            center=surf_center,
            width=surf_w, height=surf_h,
            azimuth=surf_az, elevation=surf_el,
            colormap=[
                "#0D0B3A",   # deep indigo (deep valleys)
                "#1B3A6B",   # dark blue
                "#2E7D8C",   # teal-blue
                "#4DB6AC",   # teal (zero crossing)
                "#8BC34A",   # lime green (rising)
                AMBER_LIGHT, # amber (peaks)
                "#FF6B35",   # warm orange (high peaks)
                "#E84855",   # red-coral (extreme peaks)
            ],
            front_stroke=2.5,
            back_stroke=0.4,
            front_opacity=0.92,
            back_opacity=0.15,
        )

        # Draw surface with stagger — dramatic build
        self.play(
            LaggedStart(
                *(ShowCreation(c) for c in landscape),
                lag_ratio=0.018,
            ),
            run_time=3.0,
        )

        # Camera zoom INTO the surface for the GD descent
        self.play(
            self.frame.animate.scale(0.85).shift(DOWN * 0.3),
            run_time=0.6,
        )

        # GD path: start near peak, descend through saddle to valley
        gd_xy = [
            (0.8, 0.5),     # near the peak
            (0.4, 0.3),     # descending from peak
            (0.1, 0.1),     # crossing saddle
            (-0.2, -0.0),   # approaching valley
            (-0.4, -0.15),  # entering valley
            (-0.55, -0.25), # deep in valley
        ]
        gd_path, gd_ball, gd_screen_pts = surface_gd_path_3d(
            surface_fn, gd_xy,
            x_range=(-1.8, 1.8), y_range=(-1.8, 1.8),
            center=surf_center, width=surf_w, height=surf_h,
            azimuth=surf_az, elevation=surf_el,
            color=AMBER_LIGHT, ball_radius=0.16,
            stroke_width=3.5,
        )

        # Add glow ring behind ball so it pops against the mesh
        glow = Circle(
            radius=0.35, fill_color=AMBER_LIGHT, fill_opacity=0.15,
            stroke_width=0,
        )
        glow.move_to(gd_ball)
        glow.add_updater(lambda m: m.move_to(gd_ball))
        self.add(glow)

        self.play(ShowCreation(gd_path), run_time=0.6)

        smooth_path = VMobject()
        smooth_path.set_points_smoothly(gd_screen_pts)
        self.play(MoveAlongPath(gd_ball, smooth_path), run_time=2.0)
        self.add(gd_ball)
        add_pulse(gd_ball, amplitude=0.2, frequency=2.5, base_opacity=0.9)

        self.wait(0.5)
        # ACT2: 0.2+0.4+0.2+3.0+0.6+0.6+2.0+0.5 = 7.5 → cumul = 10.0s

        # ═══════════════════════════════════════════════════
        # ACT 3: u^T W c — Matrix Multiplication (10 → 14s)
        # ═══════════════════════════════════════════════════

        gd_ball.clear_updaters()
        glow.clear_updaters()

        # Zoom back out while fading surface
        self.play(
            self.frame.animate.scale(1 / 0.85).shift(UP * 0.3),
            FadeOut(landscape), FadeOut(gd_path), FadeOut(gd_ball),
            FadeOut(glow), FadeOut(sigma_hl),
            run_time=0.6,
        )

        w_hl = equation_highlight(eq, "W", color=AMBER, buff=0.06)
        self.play(FadeIn(w_hl), run_time=0.2)

        # Matrix multiplication: u × W × c → s
        rng = np.random.RandomState(42)

        u_vals = rng.randn(8)
        u_vec = embedding_vector(u_vals, cell_width=0.35, cell_height=0.35)
        u_label = pp_tex("u", font_size=36, color="#4DB6AC")

        w_vals = rng.randn(8, 8) * 1.2
        w_mat = weight_matrix(w_vals, cell_size=0.35)
        w_label = pp_tex("W", font_size=36, color=AMBER)

        c_vals = rng.randn(8)
        c_vec = embedding_vector(c_vals, cell_width=0.35, cell_height=0.35)
        c_label = pp_tex("c", font_size=36, color=POSITIVE)

        # Position: centered, closer to equation (less dead space)
        w_mat.move_to(DOWN * 0.5)
        u_vec.next_to(w_mat, LEFT, buff=1.0)
        c_vec.next_to(w_mat, RIGHT, buff=1.0)

        u_label.next_to(u_vec, UP, buff=0.2)
        w_label.next_to(w_mat, UP, buff=0.2)
        c_label.next_to(c_vec, UP, buff=0.2)

        times1 = pp_tex(r"\times", font_size=28, color=TEXT_MUTED)
        times1.move_to((u_vec.get_right() + w_mat.get_left()) / 2)
        times2 = pp_tex(r"\times", font_size=28, color=TEXT_MUTED)
        times2.move_to((w_mat.get_right() + c_vec.get_left()) / 2)

        # Animate: u, W, c appear in sequence
        self.play(
            FadeIn(u_vec, shift=UP * 0.3), FadeIn(u_label),
            run_time=0.4,
        )
        self.play(
            LaggedStart(
                *(FadeIn(cell, scale=0.7) for cell in w_mat),
                lag_ratio=0.008,
            ),
            FadeIn(w_label),
            run_time=0.7,
        )
        self.play(
            FadeIn(c_vec, shift=UP * 0.3), FadeIn(c_label),
            FadeIn(times1), FadeIn(times2),
            run_time=0.4,
        )

        # Score result
        result_arrow = Arrow(
            w_mat.get_bottom() + DOWN * 0.15,
            w_mat.get_bottom() + DOWN * 0.9,
            buff=0.05,
            stroke_color=AMBER, stroke_width=2.5,
        )
        score_text = pp_tex(r"s = 0.73", font_size=32, color=AMBER_LIGHT)
        score_text.next_to(result_arrow, DOWN, buff=0.12)

        self.play(
            GrowArrow(result_arrow),
            FadeIn(score_text, shift=UP * 0.15),
            run_time=0.6,
        )

        self.wait(0.3)
        # ACT3: 0.6+0.2+0.4+0.7+0.4+0.6+0.3 = 3.2 → total from 10.0 = 13.2s
        # Let's add 0.8s more wait for 14.0s
        self.wait(0.5)
        # cumul ≈ 14.0s

        # ═══════════════════════════════════════════════════
        # ACT 4: Training Signal (14 → 18s)
        # ═══════════════════════════════════════════════════

        w_mat[0].clear_updaters() if hasattr(w_mat[0], '_stroke_t') else None
        mat_all = VGroup(
            u_vec, u_label, w_mat, w_label, c_vec, c_label,
            times1, times2, result_arrow, score_text,
        )
        self.play(
            FadeOut(w_hl),
            mat_all.animate.scale(0.4).move_to(LEFT * 5.0 + DOWN * 0.6).set_opacity(0.35),
            run_time=0.5,
        )

        # Training curves — large
        axes, ax_labels = pp_axes(
            x_range=(0, 100, 25), y_range=(0, 1.0, 0.25),
            width=8.0, height=4.2,
            x_label="Training Steps", y_label="Accuracy",
        )
        axes_group = VGroup(axes, ax_labels)
        axes_group.move_to(RIGHT * 0.8 + DOWN * 0.3)

        train_curve = sigmoid_curve(
            axes, midpoint=30, steepness=0.12, floor=0.05, ceiling=0.97,
            color=AMBER, stroke_width=3.0,
        )
        val_curve = sigmoid_curve(
            axes, midpoint=55, steepness=0.08, floor=0.05, ceiling=0.90,
            color=LAVENDER, stroke_width=3.0,
        )
        band = regime_band(axes, 32, 58, color=NEGATIVE, opacity=0.1, label="overfit gap")

        train_leg = VGroup(
            Line(ORIGIN, RIGHT * 0.4, stroke_color=AMBER, stroke_width=3),
            pp_label("Train", font_size=16, color=AMBER),
        ).arrange(RIGHT, buff=0.1)
        val_leg = VGroup(
            Line(ORIGIN, RIGHT * 0.4, stroke_color=LAVENDER, stroke_width=3),
            pp_label("Val", font_size=16, color=LAVENDER),
        ).arrange(RIGHT, buff=0.1)
        legend = VGroup(train_leg, val_leg).arrange(RIGHT, buff=0.5)
        legend.next_to(axes, UP, buff=0.15)

        self.play(FadeIn(axes_group), FadeIn(legend), run_time=0.4)
        self.play(
            trace_curve(train_curve, run_time=1.5),
            trace_curve(val_curve, run_time=1.5),
            FadeIn(band[0], run_time=1.5),
            run_time=1.5,
        )
        self.play(FadeIn(band[1]), run_time=0.2)

        # Liveness
        add_stroke_pulse(train_curve, min_width=2.5, max_width=4.0, frequency=2.0)

        self.wait(1.4)
        # ACT4: 0.5+0.4+1.5+0.2+1.4 = 4.0 → cumul ≈ 18.0s

        train_curve.clear_updaters()
