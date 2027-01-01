from manimlib import *
import numpy as np


class Seg340_c5_recap(Scene):
    """
    Recap-summary: bifurcating trajectory diagram compressing
    chapter 5's evidence into a fork metaphor — regularization
    as phase-transition gate — then collapses into a portable glyph.
    Target duration: 10.773 s
    """

    def construct(self):
        # ── color language ────────────────────────────────────
        GROK_COLOR = GREEN_C
        MEMO_COLOR = RED_C
        GAP_COLOR = YELLOW
        AXIS_COLOR = GREY_B
        GLYPH_COLOR = WHITE

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Beat 1: Continuity anchor from c5-s5 (~2.0 s) ────
        # Small evidence-box thumbnail from previous segment,
        # shrinks to upper-right corner as a persistent badge
        evidence_thumb = RoundedRectangle(
            width=2.4, height=1.6, corner_radius=0.12,
            stroke_color=GREEN_C, stroke_width=2, fill_color=BLACK, fill_opacity=0.7,
        )
        thumb_label = Text("structure learned", font_size=14, color=GREEN_C)
        thumb_label.set_backstroke(BLACK, 3)
        thumb_label.move_to(evidence_thumb)
        thumb_group = VGroup(evidence_thumb, thumb_label)
        thumb_group.center()
        self.add(thumb_group)

        self.play(
            thumb_group.animate.scale(0.45).move_to(UR * 2.8 + LEFT * 0.3 + DOWN * 0.2),
            evidence_thumb.animate.set_stroke(opacity=0.4),
            run_time=1.2,
        )
        self.wait(0.3)
        # cumulative ≈ 1.5 s

        # ── Beat 2: Fork diagram — two diverging trajectories (~4.5 s) ──
        # Axes
        x_axis = Arrow(LEFT * 4.5, RIGHT * 4.5, color=AXIS_COLOR, stroke_width=1.8)
        y_axis = Arrow(DOWN * 2.5, UP * 2.5, color=AXIS_COLOR, stroke_width=1.8)
        x_axis.shift(DOWN * 2.2 + LEFT * 0.5)
        y_axis.shift(DOWN * 2.2 + LEFT * 4.5)

        x_label = Text("training steps", font_size=16, color=AXIS_COLOR)
        x_label.set_backstroke(BLACK, 3)
        x_label.next_to(x_axis, DOWN, buff=0.15)
        y_label = Text("test accuracy", font_size=16, color=AXIS_COLOR)
        y_label.set_backstroke(BLACK, 3)
        y_label.rotate(PI / 2)
        y_label.next_to(y_axis, LEFT, buff=0.15)

        self.play(
            ShowCreation(x_axis),
            ShowCreation(y_axis),
            FadeIn(x_label, shift=UP * 0.1),
            FadeIn(y_label, shift=RIGHT * 0.1),
            run_time=1.0,
        )
        # cumulative ≈ 2.5 s

        # Shared start dot
        origin = DOWN * 2.2 + LEFT * 4.5
        start_dot = Dot(origin + RIGHT * 0.3, radius=0.1, color=WHITE)
        start_label = Text("same init", font_size=14, color=WHITE)
        start_label.set_backstroke(BLACK, 3)
        start_label.next_to(start_dot, UP, buff=0.12)

        self.play(
            GrowFromCenter(start_dot),
            FadeIn(start_label, shift=DOWN * 0.1),
            run_time=0.5,
        )

        # Fork node
        fork_pt = origin + RIGHT * 2.5 + UP * 0.8
        fork_dot = Dot(fork_pt, radius=0.09, color=YELLOW)

        # Green curve (grokking) — rises sharply after fork
        grok_points = [
            origin + RIGHT * 0.3,
            origin + RIGHT * 1.2 + UP * 0.4,
            fork_pt,
            origin + RIGHT * 4.5 + UP * 3.8,
            origin + RIGHT * 6.5 + UP * 4.2,
        ]
        grok_curve = VMobject(stroke_color=GROK_COLOR, stroke_width=3)
        grok_curve.set_points_smoothly([np.array(p) for p in grok_points])

        # Red curve (memorization) — plateaus low after fork
        memo_points = [
            origin + RIGHT * 0.3,
            origin + RIGHT * 1.2 + UP * 0.4,
            fork_pt,
            origin + RIGHT * 4.5 + UP * 1.0,
            origin + RIGHT * 6.5 + UP * 0.9,
        ]
        memo_curve = VMobject(stroke_color=MEMO_COLOR, stroke_width=3)
        memo_curve.set_points_smoothly([np.array(p) for p in memo_points])

        grok_label = Text("grokking", font_size=16, color=GROK_COLOR)
        grok_label.set_backstroke(BLACK, 3)
        grok_label.move_to(origin + RIGHT * 7.0 + UP * 4.2)
        memo_label = Text("memorization", font_size=16, color=MEMO_COLOR)
        memo_label.set_backstroke(BLACK, 3)
        memo_label.move_to(origin + RIGHT * 7.2 + UP * 0.9)

        self.play(
            ShowCreation(grok_curve),
            ShowCreation(memo_curve),
            GrowFromCenter(fork_dot),
            run_time=2.0,
        )
        self.play(
            FadeIn(grok_label, shift=LEFT * 0.2),
            FadeIn(memo_label, shift=LEFT * 0.2),
            run_time=0.5,
        )
        # cumulative ≈ 5.5 s

        # ── Beat 3: Gap region — "not a small margin" (~2.5 s) ──
        # Translucent yellow region between the two curves at the right end
        gap_top = origin + RIGHT * 5.5 + UP * 4.0
        gap_bot = origin + RIGHT * 5.5 + UP * 0.95
        gap_region = Rectangle(
            width=2.0, height=gap_top[1] - gap_bot[1],
            fill_color=GAP_COLOR, fill_opacity=0.0,
            stroke_width=0,
        )
        gap_region.move_to((np.array(gap_top) + np.array(gap_bot)) / 2)

        gap_label = Text("not a small margin", font_size=18, color=GAP_COLOR)
        gap_label.set_backstroke(BLACK, 4)
        gap_label.next_to(gap_region, RIGHT, buff=0.25)
        gap_label.set_opacity(0)

        self.play(
            gap_region.animate.set_fill(opacity=0.25),
            gap_label.animate.set_opacity(1.0),
            run_time=1.2,
        )

        # Fork label: regularization as the gate
        fork_label = Text("regularization", font_size=18, color=YELLOW)
        fork_label.set_backstroke(BLACK, 4)
        fork_label.next_to(fork_dot, DOWN, buff=0.2)

        self.play(
            FadeIn(fork_label, shift=UP * 0.1),
            fork_dot.animate.scale(1.4),
            run_time=0.8,
        )
        self.wait(0.3)
        # cumulative ≈ 7.8 s

        # ── Beat 4: Collapse into portable glyph (~2.97 s) ──────
        # Everything shrinks and merges into a compact diamond glyph
        all_diagram = VGroup(
            x_axis, y_axis, x_label, y_label,
            start_dot, start_label, fork_dot, fork_label,
            grok_curve, memo_curve, grok_label, memo_label,
            gap_region, gap_label,
        )

        # Target glyph: a diamond with a fork inside
        glyph_diamond = Square(side_length=1.2, color=GLYPH_COLOR, stroke_width=2.5)
        glyph_diamond.rotate(PI / 4)
        glyph_fork_up = Line(ORIGIN, UP * 0.35 + RIGHT * 0.2, stroke_color=GROK_COLOR, stroke_width=2.5)
        glyph_fork_down = Line(ORIGIN, DOWN * 0.2 + RIGHT * 0.25, stroke_color=MEMO_COLOR, stroke_width=2.5)
        glyph_stem = Line(LEFT * 0.3, ORIGIN, stroke_color=WHITE, stroke_width=2.5)
        glyph = VGroup(glyph_diamond, glyph_stem, glyph_fork_up, glyph_fork_down)
        glyph.move_to(ORIGIN)
        glyph.set_opacity(0)

        self.play(
            all_diagram.animate.scale(0.08).move_to(ORIGIN).set_opacity(0),
            thumb_group.animate.scale(0.7).move_to(UP * 0.6),
            glyph.animate.set_opacity(1.0),
            run_time=1.8,
        )
        self.remove(all_diagram)

        # Pulse updater on glyph diamond
        glyph_diamond._pulse_t = 0.0

        def pulse_glyph(m, dt):
            m._pulse_t += dt
            m.set_stroke(opacity=0.6 + 0.4 * np.sin(m._pulse_t * 3.0))

        glyph_diamond.add_updater(pulse_glyph)

        # Subtitle for handoff
        handoff = Text("ch 5 → ch 6", font_size=20, color=GREY_B)
        handoff.set_backstroke(BLACK, 3)
        handoff.next_to(glyph, DOWN, buff=0.35)

        self.play(
            FadeIn(handoff, shift=UP * 0.1),
            self.frame.animate.scale(0.92),
            run_time=1.0,
        )
        # cumulative ≈ 10.6 s

        self.wait(0.173)
        # cumulative ≈ 10.773 s
