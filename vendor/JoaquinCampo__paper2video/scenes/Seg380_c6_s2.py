from manimlib import *
import numpy as np


class Seg380_c6_s2(Scene):
    """
    results-plot: Loss landscape → sharpness-vs-accuracy scatter.
    Shows negative correlation (≈ −0.8) between sharpness and
    validation performance on one S5 objective.
    Target duration: 25.003 s
    """

    def construct(self):
        # ── color language ──────────────────────────────────────
        SHARP_COLOR = RED_C
        FLAT_COLOR = GREEN_C
        CORR_COLOR = YELLOW
        SURFACE_COLOR = BLUE_D
        AXIS_COLOR = GREY_A
        DOT_COLOR = TEAL_A

        self.camera.background_rgba = [0, 0, 0, 1]

        # ══════════════════════════════════════════════════════════
        # ACT 1  Loss landscape wireframe  (0 → ~7.0 s)
        # ══════════════════════════════════════════════════════════

        # 2D proxy for a loss landscape (top-down contour-style)
        landscape_axes = Axes(
            x_range=(-3, 3, 1),
            y_range=(0, 2.5, 0.5),
            width=10,
            height=5,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=2),
        )
        landscape_axes.shift(DOWN * 0.3)

        x_lab = Text("parameter space", font_size=22, color=GREY_B)
        x_lab.next_to(landscape_axes.x_axis, DOWN, buff=0.30)
        y_lab = Text("loss", font_size=22, color=GREY_B)
        y_lab.next_to(landscape_axes.y_axis, LEFT, buff=0.30).shift(UP * 0.4)

        # Loss surface curve with two distinct minima
        def loss_surface(x):
            sharp_well = 1.8 * np.exp(-8 * (x + 1.3) ** 2)
            flat_well = 1.4 * np.exp(-1.2 * (x - 1.0) ** 2)
            return 2.0 - sharp_well - flat_well

        surface_curve = landscape_axes.get_graph(
            loss_surface, x_range=(-3, 3), color=SURFACE_COLOR,
        ).set_stroke(width=4)

        title = Text("Loss landscape  ·  S5 objective", font_size=28)
        title.set_backstroke(BLACK, 4)
        title.to_edge(UP, buff=0.35)

        # Beat 1: Fade in landscape
        self.play(
            FadeIn(landscape_axes, shift=UP * 0.15),
            FadeIn(x_lab, shift=UP * 0.08),
            FadeIn(y_lab, shift=RIGHT * 0.08),
            FadeIn(title, shift=DOWN * 0.08),
            run_time=1.8,
        )
        self.play(ShowCreation(surface_curve), run_time=2.0)
        # cumul ≈ 3.8 s

        # Beat 2: Highlight sharp vs flat minima
        sharp_x, flat_x = -1.3, 1.0
        sharp_dot = Dot(
            landscape_axes.c2p(sharp_x, loss_surface(sharp_x)),
            radius=0.06, color=SHARP_COLOR,
        )
        flat_dot = Dot(
            landscape_axes.c2p(flat_x, loss_surface(flat_x)),
            radius=0.06, color=FLAT_COLOR,
        )
        sharp_label = Text("sharp", font_size=20, color=SHARP_COLOR)
        sharp_label.set_backstroke(BLACK, 3)
        sharp_label.next_to(sharp_dot, DOWN, buff=0.18)
        flat_label = Text("flat", font_size=20, color=FLAT_COLOR)
        flat_label.set_backstroke(BLACK, 3)
        flat_label.next_to(flat_dot, DOWN, buff=0.18)

        # Vertical slice lines to visualise curvature
        sharp_slice = VGroup(*[
            DashedLine(
                landscape_axes.c2p(sharp_x + dx, loss_surface(sharp_x)),
                landscape_axes.c2p(sharp_x + dx, loss_surface(sharp_x + dx)),
                dash_length=0.05, color=SHARP_COLOR, stroke_width=2,
            ) for dx in [-0.35, 0.35]
        ])
        flat_slice = VGroup(*[
            DashedLine(
                landscape_axes.c2p(flat_x + dx, loss_surface(flat_x)),
                landscape_axes.c2p(flat_x + dx, loss_surface(flat_x + dx)),
                dash_length=0.05, color=FLAT_COLOR, stroke_width=2,
            ) for dx in [-0.7, 0.7]
        ])

        self.play(
            FadeIn(sharp_dot), FadeIn(flat_dot),
            FadeIn(sharp_label, shift=UP * 0.06),
            FadeIn(flat_label, shift=UP * 0.06),
            ShowCreation(sharp_slice), ShowCreation(flat_slice),
            run_time=2.0,
        )
        self.wait(0.5)
        # cumul ≈ 6.3 s

        # Pulse minima to keep alive before transition
        sharp_dot._t = 0.0

        def pulse_sharp(m, dt):
            m._t += dt
            m.set_opacity(0.8 + 0.2 * np.sin(m._t * 4))

        sharp_dot.add_updater(pulse_sharp)
        flat_dot._t = 0.0

        def pulse_flat(m, dt):
            m._t += dt
            m.set_opacity(0.8 + 0.2 * np.sin(m._t * 4))

        flat_dot.add_updater(pulse_flat)
        self.wait(0.7)
        # cumul ≈ 7.0 s

        # ══════════════════════════════════════════════════════════
        # ACT 2  Transform into scatter plot  (7.0 → ~15.5 s)
        # ══════════════════════════════════════════════════════════

        sharp_dot.clear_updaters()
        flat_dot.clear_updaters()
        sharp_dot.set_opacity(1)
        flat_dot.set_opacity(1)

        # Scatter axes: sharpness (x) vs validation accuracy (y)
        scatter_axes = Axes(
            x_range=(0, 10, 2),
            y_range=(0, 1.0, 0.2),
            width=9,
            height=5,
            axis_config=dict(
                stroke_color=AXIS_COLOR, stroke_width=2,
                include_ticks=True, include_tip=True,
            ),
        )
        scatter_axes.shift(DOWN * 0.3)

        sx_lab = Text("Sharpness (Hessian trace)", font_size=22, color=GREY_B)
        sx_lab.next_to(scatter_axes.x_axis, DOWN, buff=0.30)
        sy_lab = Text("Val accuracy", font_size=22, color=GREY_B)
        sy_lab.rotate(PI / 2)
        sy_lab.next_to(scatter_axes.y_axis, LEFT, buff=0.30)

        scatter_title = Text(
            "Sharpness vs Accuracy  ·  S5 objective", font_size=28,
        )
        scatter_title.set_backstroke(BLACK, 4)
        scatter_title.to_edge(UP, buff=0.35)

        # Morph landscape → scatter axes
        self.play(
            ReplacementTransform(landscape_axes, scatter_axes),
            FadeOut(surface_curve),
            FadeOut(sharp_slice), FadeOut(flat_slice),
            FadeOut(sharp_dot), FadeOut(flat_dot),
            FadeOut(sharp_label), FadeOut(flat_label),
            ReplacementTransform(x_lab, sx_lab),
            ReplacementTransform(y_lab, sy_lab),
            FadeTransform(title, scatter_title),
            run_time=2.5,
        )
        # cumul ≈ 9.5 s

        # Generate scatter data: negative correlation ≈ −0.8
        rng = np.random.RandomState(42)
        n_pts = 24
        sharpness = rng.uniform(1.0, 9.0, n_pts)
        sharpness.sort()
        # Linear trend with noise for r ≈ −0.8
        val_acc = np.clip(
            0.92 - 0.075 * sharpness + rng.normal(0, 0.05, n_pts),
            0.05, 0.98,
        )

        dots = VGroup(*[
            Dot(scatter_axes.c2p(s, a), radius=0.05, color=DOT_COLOR)
            for s, a in zip(sharpness, val_acc)
        ])

        # Color-code dots: low sharpness → green, high → red
        for dot, s in zip(dots, sharpness):
            t = (s - 1.0) / 8.0
            dot.set_color(interpolate_color(FLAT_COLOR, SHARP_COLOR, t))

        self.play(
            LaggedStartMap(FadeIn, dots, lag_ratio=0.06),
            run_time=2.5,
        )
        self.wait(0.5)
        # cumul ≈ 12.5 s

        # Beat 3: Draw best-fit line showing negative trend
        fit_coeffs = np.polyfit(sharpness, val_acc, 1)  # slope, intercept
        fit_line = VMobject(stroke_color=CORR_COLOR, stroke_width=3)
        xs_fit = np.linspace(0.5, 9.5, 60)
        fit_line.set_points_smoothly([
            scatter_axes.c2p(x, fit_coeffs[0] * x + fit_coeffs[1])
            for x in xs_fit
        ])

        corr_label = Tex(r"r \approx -0.8").scale(0.7)
        corr_label.set_color(CORR_COLOR)
        corr_label.set_backstroke(BLACK, 4)
        corr_label.next_to(
            scatter_axes.c2p(7.0, fit_coeffs[0] * 7.0 + fit_coeffs[1]),
            UP, buff=0.25,
        )

        self.play(ShowCreation(fit_line), run_time=1.5)
        self.play(FadeIn(corr_label, shift=DOWN * 0.08), run_time=0.8)
        self.wait(0.7)
        # cumul ≈ 15.5 s

        # ══════════════════════════════════════════════════════════
        # ACT 3  Annotation & single-task limitation  (15.5 → 25.0 s)
        # ══════════════════════════════════════════════════════════

        # Beat 4: Highlight the two extremes
        # Flat-minimum cluster (high accuracy)
        flat_region = Circle(radius=0.55, color=FLAT_COLOR, stroke_width=2)
        flat_region.move_to(scatter_axes.c2p(2.0, 0.80))
        flat_tag = Text("flat minima", font_size=18, color=FLAT_COLOR)
        flat_tag.set_backstroke(BLACK, 3)
        flat_tag.next_to(flat_region, UP, buff=0.12)

        # Sharp-minimum cluster (low accuracy)
        sharp_region = Circle(radius=0.55, color=SHARP_COLOR, stroke_width=2)
        sharp_region.move_to(scatter_axes.c2p(8.0, 0.30))
        sharp_tag = Text("sharp minima", font_size=18, color=SHARP_COLOR)
        sharp_tag.set_backstroke(BLACK, 3)
        sharp_tag.next_to(sharp_region, DOWN, buff=0.12)

        self.play(
            ShowCreation(flat_region), FadeIn(flat_tag, shift=DOWN * 0.06),
            ShowCreation(sharp_region), FadeIn(sharp_tag, shift=UP * 0.06),
            run_time=2.0,
        )
        self.wait(0.5)
        # cumul ≈ 18.0 s

        # Beat 5: Annotation — "grokking ↔ flat minima" hypothesis
        hypothesis = Tex(
            r"\text{grokking}\ \longleftrightarrow\ \text{flat minima}",
        ).scale(0.62)
        hypothesis.set_color(WHITE)
        hypothesis.set_backstroke(BLACK, 5)
        hypothesis.next_to(scatter_axes, RIGHT, buff=0.3).shift(UP * 1.2)

        arrow_to_flat = Arrow(
            hypothesis.get_bottom(),
            flat_region.get_right() + RIGHT * 0.1,
            buff=0.08, stroke_width=3, tip_length=0.12,
        ).set_color(FLAT_COLOR)

        self.play(
            FadeIn(hypothesis, shift=LEFT * 0.1),
            GrowArrow(arrow_to_flat),
            run_time=1.8,
        )
        self.wait(0.5)
        # cumul ≈ 20.3 s

        # Beat 6: Caveat box — single task limitation
        caveat_box = RoundedRectangle(
            width=4.0, height=1.4, corner_radius=0.10,
        )
        caveat_box.set_stroke(GREY_B, 1.5).set_fill(GREY_E, 0.15)
        caveat_box.next_to(scatter_axes, RIGHT, buff=0.3).shift(DOWN * 0.9)

        caveat_line1 = Text("single S5 objective", font_size=20, color=GREY_A)
        caveat_line2 = Text("preliminary evidence", font_size=20, color=GREY_A)
        caveat_text = VGroup(caveat_line1, caveat_line2).arrange(DOWN, buff=0.14)
        caveat_text.move_to(caveat_box)

        self.play(
            FadeIn(caveat_box, shift=UP * 0.08),
            FadeIn(caveat_text, shift=UP * 0.08),
            run_time=1.5,
        )
        # cumul ≈ 21.8 s

        # Beat 7: Camera constrains frame to embody evidential limitation
        self.play(
            self.frame.animate.scale(0.88).move_to(
                scatter_axes.c2p(5.0, 0.5) + RIGHT * 0.4
            ),
            FadeOut(arrow_to_flat),
            FadeOut(hypothesis),
            run_time=2.0,
        )
        # cumul ≈ 23.8 s

        # Hold final frame
        self.wait(1.203)
        # cumul ≈ 25.003 s
