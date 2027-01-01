from manimlib import *
import numpy as np


class Seg390_c6_s3(Scene):
    """
    Problem-contrast: juxtapose double descent (x = model size) vs
    grokking (x = optimization steps) to visually negate their
    equivalence despite superficial curve similarity.
    Target duration: 23.808 s
    """

    def construct(self):
        # ── color language ────────────────────────────────────────
        DD_COLOR = TEAL_C          # double descent
        GROK_COLOR = YELLOW        # grokking
        TRAIN_COLOR = BLUE_C
        AXIS_COLOR = GREY_A
        LABEL_COLOR = WHITE
        NEGATE_COLOR = RED_C

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Beat 1: Inherited 3D surface → flatten to 2D plane (~4.5 s) ──
        # Simulate inherited loss landscape as a grid of lines
        grid_lines = VGroup()
        for u in np.linspace(-3, 3, 12):
            pts = [
                np.array([
                    u * 0.6 + 0.1 * np.sin(v),
                    0.8 * np.exp(-0.15 * (u**2 + v**2)) - 0.2 * v * 0.05,
                    0,
                ])
                for v in np.linspace(-3, 3, 30)
            ]
            grid_lines.add(
                VMobject(stroke_color=BLUE_C, stroke_width=1.5, stroke_opacity=0.4)
                .set_points_smoothly([p for p in pts])
            )
        for v in np.linspace(-3, 3, 12):
            pts = [
                np.array([
                    u * 0.6 + 0.1 * np.sin(v),
                    0.8 * np.exp(-0.15 * (u**2 + v**2)) - 0.2 * v * 0.05,
                    0,
                ])
                for u in np.linspace(-3, 3, 30)
            ]
            grid_lines.add(
                VMobject(stroke_color=BLUE_C, stroke_width=1.5, stroke_opacity=0.4)
                .set_points_smoothly([p for p in pts])
            )
        grid_lines.set_height(4).center()
        self.add(grid_lines)

        # Flatten grid to a thin horizontal line → then fade
        flat_line = Line(LEFT * 5.5, RIGHT * 5.5, stroke_color=AXIS_COLOR, stroke_width=1)
        flat_line.move_to(ORIGIN)

        self.play(
            grid_lines.animate.stretch(0.01, 1).set_stroke(opacity=0.15),
            run_time=1.8,
        )
        self.play(
            FadeOut(grid_lines),
            FadeIn(flat_line),
            run_time=0.8,
        )
        self.play(FadeOut(flat_line), run_time=0.4)
        self.wait(0.3)
        # cumulative ≈ 3.3 s

        # ── Beat 2: Left panel — Double Descent (3.3 → ~11.3 s) ──
        left_axes = Axes(
            x_range=(0, 10, 2),
            y_range=(0, 1.2, 0.3),
            width=5,
            height=3.5,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=2),
        )
        left_axes.shift(LEFT * 3.3 + DOWN * 0.3)

        lx_label = Text("model size", font_size=18, color=GREY_B)
        lx_label.next_to(left_axes.x_axis, DOWN, buff=0.25)
        ly_label = Text("test error", font_size=18, color=GREY_B)
        ly_label.next_to(left_axes.y_axis, LEFT, buff=0.25).shift(UP * 0.3)

        dd_title = Text("Double Descent", font_size=26, color=DD_COLOR)
        dd_title.set_backstroke(BLACK, 4)
        dd_title.next_to(left_axes, UP, buff=0.35)

        # U-shaped double descent curve
        def double_descent(x):
            # Classic: decreases, rises at interpolation threshold, decreases again
            base = 0.8 * np.exp(-0.5 * x) + 0.1
            bump = 0.55 * np.exp(-2.0 * (x - 4.0) ** 2)
            return np.clip(base + bump, 0.05, 1.15)

        dd_curve = left_axes.get_graph(
            double_descent,
            x_range=(0.3, 10),
            color=DD_COLOR,
        )
        dd_curve.set_stroke(width=3)

        self.play(
            FadeIn(left_axes),
            FadeIn(lx_label, shift=UP * 0.1),
            FadeIn(ly_label, shift=RIGHT * 0.1),
            run_time=1.2,
        )
        self.play(
            FadeIn(dd_title, shift=DOWN * 0.15),
            run_time=0.8,
        )
        self.play(
            ShowCreation(dd_curve),
            run_time=2.5,
        )

        # Annotate the bump
        bump_dot = Dot(left_axes.c2p(4.0, double_descent(4.0)), color=NEGATE_COLOR, radius=0.07)
        bump_label = Text("interpolation\nthreshold", font_size=16, color=NEGATE_COLOR)
        bump_label.set_backstroke(BLACK, 3)
        bump_label.next_to(bump_dot, UR, buff=0.15)

        self.play(
            FadeIn(bump_dot, scale=2),
            FadeIn(bump_label, shift=DOWN * 0.1),
            run_time=1.0,
        )
        self.wait(0.5)
        # cumulative ≈ 9.3 s

        # ── Divider ──
        divider = DashedLine(
            UP * 3, DOWN * 3,
            color=GREY_B, stroke_width=1.5, dash_length=0.15,
        )

        self.play(ShowCreation(divider), run_time=0.5)
        # cumulative ≈ 9.8 s

        # ── Beat 3: Right panel — Grokking (9.8 → ~17.8 s) ──
        right_axes = Axes(
            x_range=(0, 100, 20),
            y_range=(0, 1.1, 0.2),
            width=5,
            height=3.5,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=2),
        )
        right_axes.shift(RIGHT * 3.3 + DOWN * 0.3)

        rx_label = Text("optimization steps", font_size=18, color=GREY_B)
        rx_label.next_to(right_axes.x_axis, DOWN, buff=0.25)
        ry_label = Text("accuracy", font_size=18, color=GREY_B)
        ry_label.next_to(right_axes.y_axis, LEFT, buff=0.25).shift(UP * 0.3)

        grok_title = Text("Grokking", font_size=26, color=GROK_COLOR)
        grok_title.set_backstroke(BLACK, 4)
        grok_title.next_to(right_axes, UP, buff=0.35)

        # Train accuracy: fast rise
        def train_acc(x):
            return np.clip(1.0 - np.exp(-0.15 * x), 0, 1.0)

        # Val accuracy: delayed sharp rise
        def val_acc(x):
            return np.clip(1.0 / (1.0 + np.exp(-0.25 * (x - 75))), 0, 1.0)

        train_curve = right_axes.get_graph(train_acc, x_range=(0, 100), color=TRAIN_COLOR)
        train_curve.set_stroke(width=3)

        val_curve = right_axes.get_graph(val_acc, x_range=(0, 100), color=GROK_COLOR)
        val_curve.set_stroke(width=3)

        train_lbl = Text("train", font_size=18, color=TRAIN_COLOR)
        train_lbl.set_backstroke(BLACK, 3)
        train_lbl.next_to(right_axes.c2p(35, train_acc(35)), UP, buff=0.15)

        val_lbl = Text("val", font_size=18, color=GROK_COLOR)
        val_lbl.set_backstroke(BLACK, 3)
        val_lbl.next_to(right_axes.c2p(90, val_acc(90)), UP, buff=0.15)

        self.play(
            FadeIn(right_axes),
            FadeIn(rx_label, shift=UP * 0.1),
            FadeIn(ry_label, shift=RIGHT * 0.1),
            run_time=1.2,
        )
        self.play(
            FadeIn(grok_title, shift=DOWN * 0.15),
            run_time=0.8,
        )
        self.play(
            ShowCreation(train_curve),
            FadeIn(train_lbl, shift=DOWN * 0.1),
            run_time=2.0,
        )
        self.play(
            ShowCreation(val_curve),
            FadeIn(val_lbl, shift=DOWN * 0.1),
            run_time=2.0,
        )
        self.wait(0.5)
        # cumulative ≈ 16.3 s

        # ── Beat 4: Negate equivalence — big ≠ between panels (16.3 → ~23.8 s) ──

        # Highlight x-axis labels to emphasise the difference
        lx_highlight = lx_label.copy().set_color(DD_COLOR)
        rx_highlight = rx_label.copy().set_color(GROK_COLOR)

        self.play(
            Transform(lx_label, lx_highlight),
            Transform(rx_label, rx_highlight),
            run_time=0.8,
        )

        # Big ≠ symbol
        neq = Tex(r"\neq", font_size=90, color=NEGATE_COLOR)
        neq.set_backstroke(BLACK, 5)
        neq.move_to(ORIGIN + UP * 0.5)

        self.play(
            FadeIn(neq, scale=2.5),
            run_time=1.2,
        )

        # Underline summary text
        summary = Text(
            "different independent variable",
            font_size=22,
            color=LABEL_COLOR,
        )
        summary.set_backstroke(BLACK, 4)
        summary.next_to(neq, DOWN, buff=0.4)

        self.play(FadeIn(summary, shift=UP * 0.15), run_time=1.0)
        self.wait(0.8)
        # cumulative ≈ 20.1 s

        # Fade bump annotation and pulse the ≠
        self.play(
            FadeOut(bump_dot),
            FadeOut(bump_label),
            run_time=0.6,
        )

        neq._pulse_t = 0.0

        def pulse_neq(m, dt):
            m._pulse_t += dt
            s = 1.0 + 0.06 * np.sin(m._pulse_t * 4)
            m.scale(s / m._pulse_t_prev if hasattr(m, '_pulse_t_prev') else 1)
            m._pulse_t_prev = s

        # Simpler opacity pulse
        def pulse_opacity(m, dt):
            m._pulse_t += dt
            m.set_opacity(0.8 + 0.2 * np.sin(m._pulse_t * 3))

        neq.add_updater(pulse_opacity)

        self.wait(1.5)
        # cumulative ≈ 22.2 s

        # ── Closing — camera pulls in slightly ──
        self.play(
            self.frame.animate.scale(0.95).shift(UP * 0.15),
            run_time=1.608,
        )
        # cumulative ≈ 23.808 s
