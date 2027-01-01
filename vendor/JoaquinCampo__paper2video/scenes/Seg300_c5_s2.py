from manimlib import *
import numpy as np


class Seg300_c5_s2(Scene):
    """
    Mechanism-flow: falsify proximity hypothesis, reveal compression.
    Target duration: 20.651 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        GOLD = "#FFD700"
        TEAL = "#2EC4B6"
        CORAL = "#FF6B6B"
        FUNNEL_TOP = "#63B3ED"
        FUNNEL_BOT = "#2B6CB0"

        np.random.seed(42)

        # ════════════════════════════════════════════════════════
        # BEAT 1  – Inherited bar chart → fork into two gauges
        # ≈ 6.0 s
        # ════════════════════════════════════════════════════════

        # Simulated bar chart from c5-s1 (4 regularisation bars)
        bar_names = ["Dropout", "Wt Decay", "Data Aug", "Label Sm"]
        bar_vals = [0.72, 0.85, 0.64, 0.58]
        bars = VGroup()
        bar_labels = VGroup()
        bar_w, bar_gap = 0.9, 0.3
        total_w = len(bar_vals) * bar_w + (len(bar_vals) - 1) * bar_gap
        start_x = -total_w / 2

        for i, (val, name) in enumerate(zip(bar_vals, bar_names)):
            h = val * 3.5
            bar = Rectangle(
                width=bar_w, height=h,
                fill_color=TEAL if i != 1 else GOLD,
                fill_opacity=0.85,
                stroke_color=WHITE, stroke_width=1.5,
            )
            x = start_x + i * (bar_w + bar_gap) + bar_w / 2
            bar.move_to(np.array([x, -1.75 + h / 2, 0]))
            bars.add(bar)
            lbl = Text(name, font_size=18, color=GREY_B)
            lbl.next_to(bar, DOWN, buff=0.15)
            bar_labels.add(lbl)

        x_axis = Line(
            np.array([start_x - 0.2, -1.75, 0]),
            np.array([start_x + total_w + 0.2, -1.75, 0]),
            stroke_color=GREY_A, stroke_width=2,
        )
        chart_title = Text("Regularisation Methods", font_size=24, color=WHITE)
        chart_title.next_to(x_axis, UP, buff=3.8)

        chart_group = VGroup(x_axis, bars, bar_labels, chart_title)

        # Fade in the inherited chart
        self.play(FadeIn(chart_group, shift=UP * 0.3), run_time=1.2)
        # cumulative ≈ 1.2 s

        # Pulse the weight-decay bar gold
        wd_bar = bars[1]
        wd_bar_orig_color = GOLD
        self.play(
            wd_bar.animate.set_fill(WHITE, opacity=1.0),
            run_time=0.4,
        )
        self.play(
            wd_bar.animate.set_fill(wd_bar_orig_color, opacity=0.85),
            run_time=0.4,
        )
        # cumulative ≈ 2.0 s

        # Fade out non-wd bars and labels, keep wd bar
        others = VGroup(
            *[bars[i] for i in [0, 2, 3]],
            *[bar_labels[i] for i in [0, 2, 3]],
            x_axis, chart_title, bar_labels[1],
        )
        self.play(FadeOut(others, shift=DOWN * 0.3), run_time=0.8)
        # cumulative ≈ 2.8 s

        # ── Build two gauge outlines ──
        gauge_h, gauge_w = 3.5, 0.7
        gauge_spacing = 3.0

        def make_gauge(label_text, x_pos, color):
            outline = Rectangle(
                width=gauge_w, height=gauge_h,
                stroke_color=GREY_A, stroke_width=2,
                fill_opacity=0.0,
            )
            outline.move_to(np.array([x_pos, 0, 0]))
            lbl = Text(label_text, font_size=18, color=color)
            lbl.next_to(outline, DOWN, buff=0.25)
            return VGroup(outline, lbl)

        gauge_left = make_gauge("decay → 0", -gauge_spacing / 2, TEAL)
        gauge_right = make_gauge("decay → init", gauge_spacing / 2, CORAL)

        # Transform wd_bar into the two gauge outlines
        left_outline = gauge_left[0]
        right_outline = gauge_right[0]

        wd_bar_copy = wd_bar.copy()
        self.add(wd_bar_copy)
        self.play(
            ReplacementTransform(wd_bar, left_outline),
            ReplacementTransform(wd_bar_copy, right_outline),
            run_time=1.5,
        )
        self.play(
            FadeIn(gauge_left[1], shift=UP * 0.1),
            FadeIn(gauge_right[1], shift=UP * 0.1),
            run_time=0.6,
        )
        # cumulative ≈ 4.9 s

        vs_label = Text("vs", font_size=28, color=GREY_A)
        vs_label.move_to(ORIGIN + UP * 0.0)
        self.play(FadeIn(vs_label), run_time=0.4)
        # cumulative ≈ 5.3 s

        self.wait(0.35)
        # cumulative ≈ 5.65 s

        # ════════════════════════════════════════════════════════
        # BEAT 2  – Gauges fill with animated bars + delta
        # ≈ 7.5 s
        # ════════════════════════════════════════════════════════

        left_pct, right_pct = 0.82, 0.68
        left_fill_h = left_pct * gauge_h
        right_fill_h = right_pct * gauge_h

        left_fill = Rectangle(
            width=gauge_w - 0.08, height=0.01,
            fill_color=TEAL, fill_opacity=0.8,
            stroke_width=0,
        )
        left_fill.move_to(left_outline.get_bottom() + UP * 0.005, DOWN)

        right_fill = Rectangle(
            width=gauge_w - 0.08, height=0.01,
            fill_color=CORAL, fill_opacity=0.8,
            stroke_width=0,
        )
        right_fill.move_to(right_outline.get_bottom() + UP * 0.005, DOWN)

        self.add(left_fill, right_fill)

        # Animate fill growth
        left_fill_target = left_fill.copy().stretch_to_fit_height(left_fill_h)
        left_fill_target.move_to(left_outline.get_bottom() + UP * left_fill_h / 2, ORIGIN)

        right_fill_target = right_fill.copy().stretch_to_fit_height(right_fill_h)
        right_fill_target.move_to(right_outline.get_bottom() + UP * right_fill_h / 2, ORIGIN)

        self.play(
            Transform(left_fill, left_fill_target),
            Transform(right_fill, right_fill_target),
            run_time=2.5,
            rate_func=smooth,
        )
        # cumulative ≈ 8.15 s

        # Percentage labels on top of fills
        left_pct_lbl = Text("82%", font_size=26, color=WHITE, weight="BOLD")
        left_pct_lbl.set_backstroke(BLACK, 4)
        left_pct_lbl.next_to(left_fill_target, UP, buff=0.15)

        right_pct_lbl = Text("68%", font_size=26, color=WHITE, weight="BOLD")
        right_pct_lbl.set_backstroke(BLACK, 4)
        right_pct_lbl.next_to(right_fill_target, UP, buff=0.15)

        self.play(
            FadeIn(left_pct_lbl, shift=DOWN * 0.1),
            FadeIn(right_pct_lbl, shift=DOWN * 0.1),
            run_time=0.7,
        )
        # cumulative ≈ 8.85 s

        # Delta bracket between gauge tops
        left_top = left_fill_target.get_top()
        right_top = right_fill_target.get_top()
        delta_line = DashedLine(
            np.array([left_outline.get_right()[0] + 0.15, left_top[1], 0]),
            np.array([right_outline.get_left()[0] - 0.15, right_top[1], 0]),
            dash_length=0.08, color=GOLD, stroke_width=2,
        )
        delta_label = Text("+14%", font_size=22, color=GOLD, weight="BOLD")
        delta_label.set_backstroke(BLACK, 4)
        delta_label.next_to(delta_line, UP, buff=0.12)

        self.play(
            ShowCreation(delta_line),
            FadeIn(delta_label, shift=DOWN * 0.05),
            run_time=1.0,
        )
        # cumulative ≈ 9.85 s

        # Bold the winner briefly
        self.play(
            left_outline.animate.set_stroke(TEAL, width=4),
            run_time=0.6,
        )
        # cumulative ≈ 10.45 s

        self.wait(0.6)
        # cumulative ≈ 11.05 s

        # ════════════════════════════════════════════════════════
        # BEAT 3  – Falsify proximity hypothesis → compression
        # ≈ 9.6 s
        # ════════════════════════════════════════════════════════

        # Shrink gauges to upper-right, make room for proximity diagram
        gauges_group = VGroup(
            gauge_left, gauge_right, vs_label,
            left_fill, right_fill,
            left_pct_lbl, right_pct_lbl,
            delta_line, delta_label,
        )
        self.play(
            gauges_group.animate.scale(0.45).to_corner(UR, buff=0.4),
            run_time=1.2,
        )
        # cumulative ≈ 12.25 s

        # Proximity hypothesis diagram: a dot for init, dotted circle
        init_dot = Dot(LEFT * 2.0, radius=0.1, color=CORAL)
        init_label = Text("init", font_size=20, color=CORAL)
        init_label.next_to(init_dot, DOWN, buff=0.15)

        prox_circle = DashedVMobject(
            Circle(radius=1.2, color=GREY_A, stroke_width=2).move_to(init_dot.get_center()),
            num_dashes=24,
        )
        prox_label = Text("staying close\nto init?", font_size=20, color=GREY_B)
        prox_label.next_to(prox_circle, RIGHT, buff=0.3)

        question = Text("?", font_size=48, color=GOLD, weight="BOLD")
        question.next_to(prox_label, RIGHT, buff=0.3)

        self.play(
            FadeIn(init_dot),
            FadeIn(init_label, shift=UP * 0.1),
            run_time=0.6,
        )
        self.play(
            ShowCreation(prox_circle),
            run_time=1.0,
        )
        self.play(
            FadeIn(prox_label, shift=LEFT * 0.1),
            FadeIn(question, scale=1.3),
            run_time=0.8,
        )
        # cumulative ≈ 14.65 s

        # Cross out the proximity hypothesis
        prox_group = VGroup(prox_circle, prox_label, init_dot, init_label, question)
        cross = Cross(prox_group, stroke_color=RED, stroke_width=[0, 5, 0])
        self.play(ShowCreation(cross), run_time=0.8)
        self.wait(0.4)
        # cumulative ≈ 15.85 s

        # Fade out crossed hypothesis
        self.play(
            FadeOut(VGroup(prox_group, cross), shift=DOWN * 0.4),
            run_time=0.8,
        )
        # cumulative ≈ 16.65 s

        # Morph the winning (left) gauge into a compression funnel
        # Bring gauges back to center first, isolate left gauge
        self.play(FadeOut(gauges_group), run_time=0.5)
        # cumulative ≈ 17.15 s

        # Build compression funnel: trapezoidal shape wide at top, narrow at bottom
        funnel_top_w = 3.5
        funnel_bot_w = 0.8
        funnel_h = 3.0
        tl = np.array([-funnel_top_w / 2, funnel_h / 2, 0])
        tr = np.array([funnel_top_w / 2, funnel_h / 2, 0])
        br = np.array([funnel_bot_w / 2, -funnel_h / 2, 0])
        bl = np.array([-funnel_bot_w / 2, -funnel_h / 2, 0])

        funnel = Polygon(
            tl, tr, br, bl,
            fill_color=FUNNEL_BOT, fill_opacity=0.6,
            stroke_color=FUNNEL_TOP, stroke_width=2.5,
        )
        funnel.move_to(DOWN * 0.2)

        # Label the funnel
        top_label = Text("high-dim weights", font_size=20, color=FUNNEL_TOP)
        top_label.next_to(funnel, UP, buff=0.2)

        bot_label = Text("low-norm rules", font_size=20, color=GOLD, weight="BOLD")
        bot_label.next_to(funnel, DOWN, buff=0.2)

        title = Text("Compression, not proximity", font_size=28, color=WHITE)
        title.set_backstroke(BLACK, 5)
        title.to_edge(UP, buff=0.5)

        self.play(
            DrawBorderThenFill(funnel),
            FadeIn(title, shift=DOWN * 0.15),
            run_time=1.5,
        )
        self.play(
            FadeIn(top_label, shift=DOWN * 0.1),
            FadeIn(bot_label, shift=UP * 0.1),
            run_time=0.7,
        )
        # cumulative ≈ 19.35 s

        # Animated dots flowing through the funnel
        flow_dots = VGroup()
        for i in range(5):
            d = Dot(
                radius=0.06,
                color=interpolate_color(FUNNEL_TOP, GOLD, i / 4),
                fill_opacity=0.9,
            )
            x_off = np.random.uniform(-funnel_top_w / 3, funnel_top_w / 3)
            d.move_to(funnel.get_top() + DOWN * 0.1 + RIGHT * x_off)
            flow_dots.add(d)

        self.play(
            LaggedStart(
                *[FadeIn(d, scale=0.5) for d in flow_dots],
                lag_ratio=0.15,
            ),
            run_time=0.5,
        )
        # cumulative ≈ 19.85 s

        # Dots slide down to funnel bottom
        targets = []
        for i, d in enumerate(flow_dots):
            t = d.copy()
            x_off = np.random.uniform(-funnel_bot_w / 4, funnel_bot_w / 4)
            t.move_to(funnel.get_bottom() + UP * 0.15 + RIGHT * x_off)
            t.set_color(GOLD)
            targets.append(t)

        self.play(
            *[Transform(d, t) for d, t in zip(flow_dots, targets)],
            run_time=0.65,
        )
        # cumulative ≈ 20.5 s

        self.wait(0.15)
        # cumulative ≈ 20.65 s  ✓
