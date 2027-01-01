from manimlib import *
import numpy as np


class Seg420_c6_bridge_to_c7(Scene):
    """
    Transition-bridge: compress three recap columns into a crystallized
    mental-model glyph via funnel-squeeze metaphor, ending with
    crystal + forward arrow to bridge into chapter 7.
    Target duration: 4.352 s
    """

    def construct(self):
        # ── color language ──────────────────────────────────────
        COL_PHENOMENON = BLUE_C
        COL_CAUSAL = GREEN_C
        COL_SCOPE = YELLOW
        FUNNEL_COLOR = GREY_B
        CRYSTAL_COLOR = WHITE
        ARROW_COLOR = YELLOW

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Beat 1: Three recap columns slide inward (~1.0 s) ──
        col_w, col_h = 1.8, 3.2
        spacing = 3.0

        def make_col(label, color, x_pos):
            rect = RoundedRectangle(
                width=col_w, height=col_h,
                corner_radius=0.15,
                stroke_color=color, stroke_width=2,
                fill_color=color, fill_opacity=0.15,
            )
            txt = Text(label, font_size=20, color=color)
            txt.set_backstroke(BLACK, 3)
            txt.move_to(rect)
            grp = VGroup(rect, txt)
            grp.move_to(RIGHT * x_pos)
            return grp

        col_left = make_col("phenomenon\nmapping", COL_PHENOMENON, -spacing)
        col_mid = make_col("causal\nexplanation", COL_CAUSAL, 0)
        col_right = make_col("scope", COL_SCOPE, spacing)

        # Start columns off-screen wide, slide inward
        col_left.shift(LEFT * 2)
        col_right.shift(RIGHT * 2)

        self.add(col_left, col_mid, col_right)

        self.play(
            col_left.animate.shift(RIGHT * 2.8),
            col_right.animate.shift(LEFT * 2.8),
            run_time=1.0,
        )
        # cumulative ≈ 1.0 s

        # ── Beat 2: Funnel fades in, columns morph to streams (~1.2 s) ──
        funnel_top_w = 4.0
        funnel_bot_w = 0.6
        funnel_h = 3.0

        funnel_pts = [
            [-funnel_top_w / 2, funnel_h / 2, 0],
            [funnel_top_w / 2, funnel_h / 2, 0],
            [funnel_bot_w / 2, -funnel_h / 2, 0],
            [-funnel_bot_w / 2, -funnel_h / 2, 0],
        ]
        funnel = Polygon(
            *funnel_pts,
            stroke_color=FUNNEL_COLOR, stroke_width=2,
            fill_color=FUNNEL_COLOR, fill_opacity=0.08,
        )

        # Thin stream targets at funnel neck
        def make_stream(color, x_off):
            line = Line(
                UP * (funnel_h / 2 - 0.3) + RIGHT * x_off,
                DOWN * (funnel_h / 2 - 0.1),
                stroke_color=color, stroke_width=4,
            )
            return line

        stream_l = make_stream(COL_PHENOMENON, -0.15)
        stream_m = make_stream(COL_CAUSAL, 0)
        stream_r = make_stream(COL_SCOPE, 0.15)

        self.play(
            FadeIn(funnel, scale=1.05),
            ReplacementTransform(col_left, stream_l),
            ReplacementTransform(col_mid, stream_m),
            ReplacementTransform(col_right, stream_r),
            run_time=1.2,
        )
        # cumulative ≈ 2.2 s

        # ── Beat 3: Squeeze — funnel constricts, crystal emerges (~2.0 s) ──
        squeeze_label = Text("distill ≠ summarize", font_size=18, color=GREY_A)
        squeeze_label.set_backstroke(BLACK, 3)
        squeeze_label.next_to(funnel, RIGHT, buff=0.3)

        # Narrow funnel
        funnel_narrow_pts = [
            [-funnel_top_w / 2 * 0.7, funnel_h / 2, 0],
            [funnel_top_w / 2 * 0.7, funnel_h / 2, 0],
            [funnel_bot_w / 4, -funnel_h / 2, 0],
            [-funnel_bot_w / 4, -funnel_h / 2, 0],
        ]
        funnel_narrow = Polygon(
            *funnel_narrow_pts,
            stroke_color=FUNNEL_COLOR, stroke_width=2,
            fill_color=FUNNEL_COLOR, fill_opacity=0.08,
        )

        # Crystal glyph — hexagonal diamond shape below funnel
        crystal = RegularPolygon(
            n=6,
            stroke_color=CRYSTAL_COLOR, stroke_width=2.5,
            fill_color=interpolate_color(BLUE_C, WHITE, 0.5),
            fill_opacity=0.35,
        )
        crystal.set_height(0.9)
        crystal.move_to(DOWN * 2.3)

        # Forward arrow
        fwd_arrow = Arrow(
            crystal.get_right() + RIGHT * 0.2,
            crystal.get_right() + RIGHT * 1.8,
            stroke_color=ARROW_COLOR, stroke_width=4,
            buff=0,
        )
        arrow_label = Text("ch 7", font_size=20, color=ARROW_COLOR)
        arrow_label.set_backstroke(BLACK, 3)
        arrow_label.next_to(fwd_arrow, UP, buff=0.12)

        self.play(
            Transform(funnel, funnel_narrow),
            FadeIn(squeeze_label, shift=LEFT * 0.2),
            FadeOut(stream_l, scale=0.3),
            FadeOut(stream_m, scale=0.3),
            FadeOut(stream_r, scale=0.3),
            FadeIn(crystal, scale=0.4),
            run_time=1.2,
        )
        self.play(
            FadeOut(funnel),
            FadeOut(squeeze_label),
            GrowArrow(fwd_arrow),
            FadeIn(arrow_label, shift=DOWN * 0.1),
            run_time=0.8,
        )
        # cumulative ≈ 4.2 s

        # ── Hold on crystal + arrow ──
        self.wait(0.152)
        # cumulative ≈ 4.352 s
