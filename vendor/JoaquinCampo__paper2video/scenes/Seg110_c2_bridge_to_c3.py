from manimlib import *
import numpy as np


class Seg110_c2_bridge_to_c3(Scene):
    """
    Transition-bridge: compress four recap objects (equation symbols,
    partial-table grid, model icon, clock icon) into a top-left
    thumbnail, then unveil an empty coordinate system as a visual
    promise — the famous training curve is about to appear.
    Target duration: 3.264 s
    """

    def construct(self):
        # ── color language ──────────────────────────────────────
        EQ_COLOR = BLUE_C
        TABLE_COLOR = YELLOW
        MODEL_COLOR = GREEN_C
        TIME_COLOR = RED_C
        AXIS_COLOR = GREY_B
        LABEL_COLOR = WHITE
        TICK_COLOR = GREY_A

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Recap objects (mirroring c2-recap's four icons) ─────
        # 1) Equation symbol
        eq = Tex("a \\circ b = c", font_size=24, color=EQ_COLOR)
        eq_border = SurroundingRectangle(eq, color=EQ_COLOR, stroke_width=1.2, buff=0.12)
        eq_obj = VGroup(eq, eq_border)
        eq_obj.move_to(UP * 1.0 + LEFT * 2.5)

        # 2) Partial-table grid
        cells = VGroup()
        for r in range(2):
            for c in range(3):
                cell = Square(side_length=0.25, stroke_color=TABLE_COLOR, stroke_width=1.0)
                cell.move_to(np.array([c * 0.28, -r * 0.28, 0]))
                if (r + c) % 2 == 0:
                    cell.set_fill(TABLE_COLOR, opacity=0.25)
                else:
                    cell.set_fill(BLACK, opacity=0.5)
                cells.add(cell)
        table_obj = VGroup(*cells)
        table_obj.move_to(UP * 1.0 + RIGHT * 2.5)

        # 3) Transformer silhouette
        layers = VGroup()
        for i, w in enumerate([1.0, 0.7, 0.45]):
            rect = Rectangle(
                width=w, height=0.2,
                stroke_color=MODEL_COLOR, stroke_width=1.2,
                fill_color=MODEL_COLOR, fill_opacity=0.2,
            )
            rect.shift(DOWN * i * 0.28)
            layers.add(rect)
        model_obj = VGroup(*layers)
        model_obj.move_to(DOWN * 1.0 + LEFT * 2.5)

        # 4) Clock icon (timeline arrow)
        clock_arrow = Arrow(LEFT * 0.6, RIGHT * 0.6, color=TIME_COLOR, stroke_width=2)
        ticks = VGroup(*[
            Line(UP * 0.07, DOWN * 0.07, stroke_color=TIME_COLOR, stroke_width=1)
            .move_to(np.array([t, 0, 0]))
            for t in np.linspace(-0.5, 0.5, 4)
        ])
        clock_obj = VGroup(clock_arrow, ticks)
        clock_obj.move_to(DOWN * 1.0 + RIGHT * 2.5)

        all_recap = VGroup(eq_obj, table_obj, model_obj, clock_obj)
        self.add(all_recap)

        # ── Beat 1: ShrinkToFit all four toward top-left (~1.0 s) ──
        thumbnail_target = UP * 2.8 + LEFT * 5.2
        thumbnail = all_recap.copy()
        thumbnail.scale(0.22)
        thumbnail.move_to(thumbnail_target)
        thumb_border = SurroundingRectangle(
            thumbnail, color=GREY_B, stroke_width=1.0, buff=0.1,
            corner_radius=0.05,
        )
        thumb_group = VGroup(thumbnail, thumb_border)

        self.play(
            ReplacementTransform(all_recap, thumbnail),
            FadeIn(thumb_border, scale=0.5),
            run_time=0.9,
        )
        # cumulative ≈ 0.9 s

        # ── Beat 2: Draw coordinate axes (~1.2 s) ──────────────
        origin = DOWN * 1.0 + LEFT * 1.5
        x_len = 8.0
        y_len = 4.5

        x_axis = Line(origin, origin + RIGHT * x_len, stroke_color=AXIS_COLOR, stroke_width=2.5)
        y_axis = Line(origin, origin + UP * y_len, stroke_color=AXIS_COLOR, stroke_width=2.5)

        x_label = Text("Optimization Steps", font_size=18, color=LABEL_COLOR)
        x_label.set_backstroke(BLACK, 3)
        x_label.next_to(x_axis, DOWN, buff=0.35)

        y_label = Text("Accuracy", font_size=18, color=LABEL_COLOR)
        y_label.set_backstroke(BLACK, 3)
        y_label.rotate(PI / 2)
        y_label.next_to(y_axis, LEFT, buff=0.35)

        self.play(
            ShowCreation(x_axis),
            run_time=0.5,
        )
        self.play(
            ShowCreation(y_axis),
            FadeIn(x_label, shift=UP * 0.1),
            FadeIn(y_label, shift=RIGHT * 0.1),
            run_time=0.6,
        )
        # cumulative ≈ 2.0 s

        # ── Beat 3: Tick marks cascade in (~1.1 s) ─────────────
        # X-axis ticks: 10², 10³, 10⁴, 10⁵
        x_tick_labels = ["10^{2}", "10^{3}", "10^{4}", "10^{5}"]
        x_tick_group = VGroup()
        for i, lbl in enumerate(x_tick_labels):
            frac = (i + 1) / (len(x_tick_labels) + 0.5)
            pos = origin + RIGHT * x_len * frac
            tick = Line(pos + UP * 0.08, pos + DOWN * 0.08, stroke_color=TICK_COLOR, stroke_width=1.5)
            tex = Tex(lbl, font_size=16, color=TICK_COLOR)
            tex.set_backstroke(BLACK, 2)
            tex.next_to(tick, DOWN, buff=0.12)
            x_tick_group.add(VGroup(tick, tex))

        # Y-axis ticks: 0%, 50%, 100%
        y_tick_labels = ["0\\%", "50\\%", "100\\%"]
        y_tick_group = VGroup()
        for i, lbl in enumerate(y_tick_labels):
            frac = i / (len(y_tick_labels) - 1)
            pos = origin + UP * y_len * frac
            tick = Line(pos + LEFT * 0.08, pos + RIGHT * 0.08, stroke_color=TICK_COLOR, stroke_width=1.5)
            tex = Tex(lbl, font_size=16, color=TICK_COLOR)
            tex.set_backstroke(BLACK, 2)
            tex.next_to(tick, LEFT, buff=0.12)
            y_tick_group.add(VGroup(tick, tex))

        self.play(
            LaggedStart(*[FadeIn(t, shift=RIGHT * 0.1) for t in x_tick_group], lag_ratio=0.15),
            LaggedStart(*[FadeIn(t, shift=UP * 0.1) for t in y_tick_group], lag_ratio=0.2),
            run_time=1.0,
        )
        # cumulative ≈ 3.0 s

        # ── Hold — let the empty chart breathe ─────────────────
        self.wait(0.264)
        # cumulative ≈ 3.264 s
