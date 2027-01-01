from manimlib import *
import numpy as np


class Seg270_c4_bridge_to_c5(Scene):
    """
    Transition-bridge: shrink the c4 recap panel (data-fraction curve,
    task-difficulty bars, compute-data tradeoff) into a compact thumbnail,
    fade in a neural-net silhouette anchored to it, then fork two diverging
    paths — memorization vs rule-learning — and preview five hyperparameter
    slots that chapter 5 will explore.
    Target duration: 8.427 s
    """

    def construct(self):
        # ── color language ──────────────────────────────────────
        CURVE_COLOR = BLUE_C
        BAR_COLOR = GREEN_C
        TRADEOFF_COLOR = YELLOW
        MODEL_COLOR = WHITE
        MEM_COLOR = RED_C
        RULE_COLOR = TEAL_C
        SLOT_COLOR = GREY_B
        ARROW_COLOR = YELLOW

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Recap panel elements (data-fraction curve, bars, tradeoff) ──
        # 1) Mini data-fraction curve
        curve_axes = VGroup(
            Line(LEFT * 0.8, RIGHT * 0.8, stroke_color=GREY_B, stroke_width=1.5),
            Line(LEFT * 0.8, LEFT * 0.8 + UP * 0.9, stroke_color=GREY_B, stroke_width=1.5),
        )
        curve_xs = np.linspace(-0.8, 0.8, 30)
        curve_pts = [
            np.array([x, 0.8 * (1 - np.exp(-2.5 * (x + 0.8))), 0])
            for x in curve_xs
        ]
        data_curve = VMobject(stroke_color=CURVE_COLOR, stroke_width=2)
        data_curve.set_points_smoothly(curve_pts)
        curve_grp = VGroup(curve_axes, data_curve)
        curve_grp.move_to(UP * 0.8 + LEFT * 3.0)

        # 2) Task-difficulty bars
        bars = VGroup()
        bar_heights = [0.6, 0.9, 0.45, 0.75]
        for i, h in enumerate(bar_heights):
            bar = Rectangle(
                width=0.25, height=h,
                stroke_color=BAR_COLOR, stroke_width=1.2,
                fill_color=BAR_COLOR, fill_opacity=0.3,
            )
            bar.move_to(ORIGIN)
            bar.align_to(ORIGIN, DOWN)
            bar.shift(RIGHT * i * 0.35)
            bars.add(bar)
        bars.move_to(UP * 0.5)

        # 3) Compute-data tradeoff icon (two crossing arrows)
        arr_a = Arrow(
            LEFT * 0.5 + DOWN * 0.3, RIGHT * 0.5 + UP * 0.3,
            stroke_color=TRADEOFF_COLOR, stroke_width=2, buff=0,
        )
        arr_b = Arrow(
            LEFT * 0.5 + UP * 0.3, RIGHT * 0.5 + DOWN * 0.3,
            stroke_color=TRADEOFF_COLOR, stroke_width=2, buff=0,
        )
        tradeoff_icon = VGroup(arr_a, arr_b)
        tradeoff_icon.move_to(DOWN * 0.5)

        recap_panel = VGroup(curve_grp, bars, tradeoff_icon)
        recap_panel.arrange(DOWN, buff=0.4)
        recap_panel.move_to(LEFT * 1.5)
        panel_border = SurroundingRectangle(
            recap_panel, color=GREY_B, stroke_width=1.5, buff=0.2,
            corner_radius=0.1,
        )
        recap_full = VGroup(recap_panel, panel_border)

        self.add(recap_full)

        # ── Beat 1: ShrinkToFit recap to narrow left strip (~1.5 s) ──
        recap_target = recap_full.copy()
        recap_target.scale(0.28)
        recap_target.move_to(LEFT * 5.5 + UP * 0.5)

        self.play(
            Transform(recap_full, recap_target),
            run_time=1.3,
        )
        self.wait(0.2)
        # cumulative ≈ 1.5 s

        # ── Beat 2: Model icon + anchor line (~1.8 s) ────────────
        # Neural-net silhouette: stacked rectangles
        layers = VGroup()
        widths = [1.4, 1.0, 0.65, 1.0, 1.4]
        for i, w in enumerate(widths):
            rect = RoundedRectangle(
                width=w, height=0.22,
                corner_radius=0.06,
                stroke_color=MODEL_COLOR, stroke_width=1.5,
                fill_color=MODEL_COLOR, fill_opacity=0.12,
            )
            rect.shift(DOWN * i * 0.32)
            layers.add(rect)
        model_icon = VGroup(*layers)
        model_icon.move_to(RIGHT * 0.5)

        # Dashed anchor line from recap thumbnail to model
        anchor_line = DashedLine(
            recap_full.get_right() + RIGHT * 0.1,
            model_icon.get_left() + LEFT * 0.1,
            stroke_color=GREY_B, stroke_width=1.5,
            dash_length=0.12,
        )

        self.play(
            FadeIn(model_icon, scale=0.6),
            ShowCreation(anchor_line),
            run_time=1.3,
        )
        self.wait(0.1)
        # cumulative ≈ 2.9 s  (adjusted from 1.5 + 1.4)

        # ── Beat 3: Fork paths — memorization vs rule learning (~2.5 s) ──
        fork_origin = model_icon.get_right() + RIGHT * 0.3

        # Two curved diverging arrows using bezier-like polylines
        def curved_path(start, end, bend_amount):
            mid = (start + end) / 2 + bend_amount
            pts = [start, mid, end]
            path = VMobject(stroke_width=3)
            path.set_points_smoothly(pts)
            return path

        mem_end = fork_origin + RIGHT * 3.2 + UP * 1.8
        rule_end = fork_origin + RIGHT * 3.2 + DOWN * 1.8

        mem_path = curved_path(fork_origin, mem_end, UP * 1.2 + RIGHT * 0.5)
        mem_path.set_stroke(MEM_COLOR, width=3)
        mem_arrow_tip = ArrowTip(angle=-PI / 6, color=MEM_COLOR)
        mem_arrow_tip.set_height(0.2)
        mem_arrow_tip.move_to(mem_end)

        rule_path = curved_path(fork_origin, rule_end, DOWN * 1.2 + RIGHT * 0.5)
        rule_path.set_stroke(RULE_COLOR, width=3)
        rule_arrow_tip = ArrowTip(angle=PI / 6, color=RULE_COLOR)
        rule_arrow_tip.set_height(0.2)
        rule_arrow_tip.move_to(rule_end)

        mem_label = Text("memorization", font_size=20, color=MEM_COLOR)
        mem_label.set_backstroke(BLACK, 3)
        mem_label.next_to(mem_end, RIGHT, buff=0.15)

        rule_label = Text("rule learning", font_size=20, color=RULE_COLOR)
        rule_label.set_backstroke(BLACK, 3)
        rule_label.next_to(rule_end, RIGHT, buff=0.15)

        # Grow paths from the model
        self.play(
            ShowCreation(mem_path),
            ShowCreation(rule_path),
            run_time=1.2,
        )
        self.play(
            FadeIn(mem_arrow_tip, scale=0.5),
            FadeIn(rule_arrow_tip, scale=0.5),
            FadeIn(mem_label, shift=LEFT * 0.2),
            FadeIn(rule_label, shift=LEFT * 0.2),
            run_time=0.8,
        )
        self.wait(0.1)
        # cumulative ≈ 5.0 s

        # ── Beat 4: Five hyperparameter slots + forward arrow (~3.0 s) ──
        question = Text(
            "which training choices tip the balance?",
            font_size=18, color=GREY_A,
        )
        question.set_backstroke(BLACK, 3)
        question.move_to(DOWN * 2.5)

        slot_labels = ["lr", "bs", "wd", "warmup", "schedule"]
        slots = VGroup()
        for lbl_text in slot_labels:
            box = RoundedRectangle(
                width=0.95, height=0.55,
                corner_radius=0.07,
                stroke_color=SLOT_COLOR, stroke_width=1.5,
                fill_color=SLOT_COLOR, fill_opacity=0.06,
            )
            lbl = Text(lbl_text, font_size=14, color=SLOT_COLOR)
            lbl.set_backstroke(BLACK, 2)
            lbl.move_to(box)
            slots.add(VGroup(box, lbl))
        slots.arrange(RIGHT, buff=0.25)
        slots.move_to(DOWN * 3.2)

        # Forward arrow to ch 5
        fwd_arrow = Arrow(
            RIGHT * 4.5 + DOWN * 0.5,
            RIGHT * 6.2 + DOWN * 0.5,
            stroke_color=ARROW_COLOR, stroke_width=4,
            buff=0,
        )
        ch5_label = Text("ch 5", font_size=20, color=ARROW_COLOR)
        ch5_label.set_backstroke(BLACK, 3)
        ch5_label.next_to(fwd_arrow, UP, buff=0.1)

        self.play(
            FadeIn(question, shift=UP * 0.15),
            LaggedStart(
                *[FadeIn(s, shift=UP * 0.2) for s in slots],
                lag_ratio=0.12,
            ),
            run_time=1.4,
        )
        self.play(
            GrowArrow(fwd_arrow),
            FadeIn(ch5_label, shift=DOWN * 0.1),
            run_time=1.0,
        )
        # cumulative ≈ 7.4 s

        # ── Pulse the rule-learning path to hint at preferred direction ──
        self.play(
            rule_path.animate.set_stroke(width=5),
            rule_label.animate.scale(1.15),
            rate_func=there_and_back,
            run_time=0.7,
        )
        # cumulative ≈ 8.1 s

        # ── Hold ──
        self.wait(0.327)
        # cumulative ≈ 8.427 s
