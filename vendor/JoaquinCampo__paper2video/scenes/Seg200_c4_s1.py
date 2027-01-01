from manimlib import *
import numpy as np


class Seg200_c4_s1(Scene):
    """
    S5 phase diagram: tradeoff curve → critical regime → bracket contrast
    → ghost-line misconception → memorizer/rule-learner bifurcation.
    Target duration: 24.299 s
    """

    def construct(self):
        # ── parameters ────────────────────────────────────────────
        x_min, x_max = 0.18, 0.42
        y_min, y_max = 0.00, 1.28

        def y_s5(x):
            return 0.14 + 1.05 / (1 + np.exp((x - 0.292) / 0.008))

        xs = np.linspace(0.20, 0.40, 120)

        # ── axes & labels ─────────────────────────────────────────
        axes = Axes(
            x_range=(x_min, x_max, 0.02),
            y_range=(y_min, y_max, 0.2),
            width=10.2,
            height=5.6,
            axis_config={"include_ticks": False, "include_tip": True, "stroke_width": 2.5},
        )
        axes.to_edge(DOWN, buff=0.85)

        x_label = Text("Training fraction", font_size=30)
        y_label = Text("Time to generalize", font_size=30)
        x_label.next_to(axes.x_axis, DOWN, buff=0.32)
        y_label.rotate(PI / 2)
        y_label.next_to(axes.y_axis, LEFT, buff=0.32)

        context_label = Text("S5 permutation group", font_size=30)
        context_label.next_to(axes, UP, buff=0.28)

        # ── generic tradeoff curve (inherited from c4-header) ─────
        generic_curve = VMobject(stroke_color=BLUE_C, stroke_width=5)
        generic_curve.set_points_smoothly([
            axes.c2p(x, 0.98 - 2.05 * (x - 0.2) + 0.7 * (x - 0.30) ** 2)
            for x in xs
        ])

        # ════════════════════════════════════════════════════════════
        # BEAT 1  – Morph generic curve into S5 data curve
        # 2.0 + 2.2 = 4.2 s                         cumul = 4.2 s
        # ════════════════════════════════════════════════════════════

        s5_curve = VMobject(stroke_color=YELLOW, stroke_width=6)
        s5_curve.set_points_smoothly([axes.c2p(x, y_s5(x)) for x in xs])

        data_x = [0.212, 0.235, 0.255, 0.275, 0.292, 0.305, 0.33, 0.362]
        data_pts = VGroup(*[
            Dot(axes.c2p(x, y_s5(x)), radius=0.045, color=TEAL_A)
            for x in data_x
        ])

        self.play(
            FadeIn(axes, shift=0.2 * UP),
            ShowCreation(generic_curve),
            FadeIn(x_label, shift=0.15 * DOWN),
            FadeIn(y_label, shift=0.15 * LEFT),
            FadeIn(context_label, shift=0.15 * UP),
            run_time=2.0,
        )
        self.play(
            Transform(generic_curve, s5_curve),
            LaggedStartMap(FadeIn, data_pts, lag_ratio=0.08),
            run_time=2.2,
        )

        # ════════════════════════════════════════════════════════════
        # BEAT 2  – Critical-regime shaded band
        # 2.8 s                                      cumul = 7.0 s
        # ════════════════════════════════════════════════════════════

        band_x0, band_x1 = 0.25, 0.33
        band = Polygon(
            axes.c2p(band_x0, y_min),
            axes.c2p(band_x1, y_min),
            axes.c2p(band_x1, y_max),
            axes.c2p(band_x0, y_max),
            fill_color=RED_E,
            fill_opacity=0.18,
            stroke_width=0,
        )
        band_label = Text("Critical regime", font_size=26, color=RED_A)
        band_label.next_to(axes.c2p(0.29, y_max), UP, buff=0.16)

        edge_dots = VGroup(
            Dot(axes.c2p(band_x0, y_s5(band_x0)), color=YELLOW, radius=0.052),
            Dot(axes.c2p(band_x1, y_s5(band_x1)), color=YELLOW, radius=0.052),
        )

        self.play(
            GrowFromEdge(band, LEFT),
            FadeIn(band_label, shift=0.1 * UP),
            FadeIn(edge_dots),
            run_time=2.8,
        )

        # ════════════════════════════════════════════════════════════
        # BEAT 3  – Δx bracket (~1 pp) and Δy bracket (~40-50%)
        # 2.6 + 3.4 = 6.0 s                         cumul = 13.0 s
        # ════════════════════════════════════════════════════════════

        # Small horizontal bracket: ~1 percentage point
        x1, x2 = 0.283, 0.293
        y_bottom = 0.05
        p1 = axes.c2p(x1, y_bottom)
        p2 = axes.c2p(x2, y_bottom)
        tick = 0.11

        dx_main = Line(p1, p2, color=GREEN_B, stroke_width=5)
        dx_t1 = Line(p1 + tick * UP, p1 + tick * DOWN, color=GREEN_B, stroke_width=5)
        dx_t2 = Line(p2 + tick * UP, p2 + tick * DOWN, color=GREEN_B, stroke_width=5)
        dx_bracket = VGroup(dx_main, dx_t1, dx_t2)
        dx_label = Text("≈1 pp", font_size=28, color=GREEN_B)
        dx_label.next_to(dx_main, DOWN, buff=0.12)

        self.play(
            DrawBorderThenFill(dx_bracket),
            FadeIn(dx_label, shift=0.08 * DOWN),
            run_time=2.6,
        )

        # Large vertical bracket: 40-50% jump in generalization time
        y_top = y_s5(x1)
        y_low = y_s5(x2)
        x_b = 0.206
        q1 = axes.c2p(x_b, y_low)
        q2 = axes.c2p(x_b, y_top)
        tick_h = 0.13

        dy_main = Line(q1, q2, color=ORANGE, stroke_width=5)
        dy_t1 = Line(q1 + tick_h * LEFT, q1 + tick_h * RIGHT, color=ORANGE, stroke_width=5)
        dy_t2 = Line(q2 + tick_h * LEFT, q2 + tick_h * RIGHT, color=ORANGE, stroke_width=5)
        dy_bracket = VGroup(dy_main, dy_t1, dy_t2)
        dy_label = Text("≈40–50%", font_size=28, color=ORANGE)
        dy_label.next_to(dy_main, LEFT, buff=0.14)

        self.play(
            GrowFromEdge(dy_bracket, DOWN),
            FadeIn(dy_label, shift=0.1 * LEFT),
            self.camera.frame.animate.scale(0.96).shift(0.08 * RIGHT + 0.02 * UP),
            run_time=3.4,
        )

        # ════════════════════════════════════════════════════════════
        # BEAT 4  – Ghost-line misconception attack
        # 2.6 + 2.5 = 5.1 s                         cumul = 18.1 s
        # ════════════════════════════════════════════════════════════

        g_start = axes.c2p(x1, y_top)
        g_end = axes.c2p(0.335, y_top - 0.22)
        ghost = DashedLine(g_start, g_end, dash_length=0.10, color=GREY_B, stroke_width=4)
        ghost_label = Text("If linear", font_size=24, color=GREY_A)
        ghost_label.next_to(ghost, UP, buff=0.10)

        self.play(
            ShowCreation(ghost),
            FadeIn(ghost_label, shift=0.06 * UP),
            run_time=2.6,
        )

        # Show the gap between ghost and real curve, then dismiss
        alpha = (x2 - x1) / (0.335 - x1)
        ghost_y_at_x2 = y_top + alpha * (-0.22)
        gap_line = Line(
            axes.c2p(x2, y_low),
            axes.c2p(x2, ghost_y_at_x2),
            color=YELLOW_C,
            stroke_width=6,
        )
        nonlinear = Text("Nonlinear!", font_size=30, color=YELLOW_C)
        nonlinear.next_to(gap_line, RIGHT, buff=0.12)

        self.play(
            ShowCreation(gap_line),
            FadeIn(nonlinear, scale=0.92),
            run_time=1.2,
        )
        self.play(
            FadeOut(ghost),
            FadeOut(ghost_label),
            FadeOut(gap_line),
            FadeOut(nonlinear),
            run_time=1.3,
        )

        # ════════════════════════════════════════════════════════════
        # BEAT 5  – Memorizer / rule-learner bifurcation fork
        # 4.0 + 2.199 = 6.199 s                     cumul = 24.299 s
        # ════════════════════════════════════════════════════════════

        fork_x = 0.304
        fork_y = y_s5(fork_x)
        fork_point = Dot(axes.c2p(fork_x, fork_y), radius=0.048, color=WHITE)

        memorizer_arrow = Arrow(
            axes.c2p(fork_x, fork_y),
            axes.c2p(0.39, fork_y + 0.03),
            buff=0,
            color=RED_B,
            stroke_width=6,
            tip_length=0.16,
        )
        learner_arrow = Arrow(
            axes.c2p(fork_x, fork_y),
            axes.c2p(0.37, 0.22),
            buff=0,
            color=GREEN_C,
            stroke_width=6,
            tip_length=0.16,
        )
        mem_label = Text("Memorizer", font_size=25, color=RED_B)
        learn_label = Text("Rule learner", font_size=25, color=GREEN_C)
        mem_label.next_to(memorizer_arrow, UP, buff=0.08)
        learn_label.next_to(learner_arrow, DOWN, buff=0.10)

        self.play(
            FadeIn(fork_point),
            GrowArrow(memorizer_arrow),
            GrowArrow(learner_arrow),
            FadeIn(mem_label, shift=0.06 * UP),
            FadeIn(learn_label, shift=0.06 * DOWN),
            FadeOut(dx_bracket),
            FadeOut(dx_label),
            FadeOut(dy_bracket),
            FadeOut(dy_label),
            run_time=4.0,
        )

        self.wait(2.199)
        # Total: 2.0+2.2+2.8+2.6+3.4+2.6+1.2+1.3+4.0+2.199 = 24.299 s
