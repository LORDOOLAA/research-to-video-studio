from manimlib import *
import numpy as np


class Seg100_c2_recap(Scene):
    """
    Recap-summary: converge four scattered experimental-design objects
    into a unified 'recipe card' emblem.  Encodes systemic
    interdependence through spatial assembly and a misconception-busting
    reject animation.
    Target duration: 12.523 s
    """

    def construct(self):
        # ── color language ────────────────────────────────────
        EQ_COLOR = BLUE_C
        TABLE_COLOR = YELLOW
        MODEL_COLOR = GREEN_C
        TIME_COLOR = RED_C
        CARD_COLOR = WHITE
        REJECT_COLOR = RED

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Four experimental-design objects at corners ───────
        # 1) Equation grid (top-left)
        eq_lines = VGroup()
        for i in range(3):
            eq = Tex(
                f"a \\circ b = c_{{{i+1}}}",
                font_size=28,
                color=EQ_COLOR,
            )
            eq.shift(UP * (0.4 - i * 0.4))
            eq_lines.add(eq)
        eq_grid = VGroup(*eq_lines)
        eq_border = SurroundingRectangle(eq_grid, color=EQ_COLOR, stroke_width=1.5, buff=0.2)
        equation_obj = VGroup(eq_grid, eq_border)
        equation_obj.move_to(UP * 2 + LEFT * 4)

        eq_label = Text("symbolic equations", font_size=16, color=EQ_COLOR)
        eq_label.set_backstroke(BLACK, 3)
        eq_label.next_to(equation_obj, DOWN, buff=0.15)

        # 2) Partial table (top-right) — grid with gaps
        table_cells = VGroup()
        for r in range(3):
            for c in range(4):
                cell = Square(side_length=0.32, stroke_color=TABLE_COLOR, stroke_width=1.2)
                cell.move_to(np.array([c * 0.36, -r * 0.36, 0]))
                if (r + c) % 3 == 0:
                    cell.set_fill(TABLE_COLOR, opacity=0.25)
                else:
                    cell.set_fill(BLACK, opacity=0.6)
                table_cells.add(cell)
        partial_table = VGroup(*table_cells)
        partial_table.move_to(UP * 2 + RIGHT * 4)

        tbl_label = Text("partial-table training", font_size=16, color=TABLE_COLOR)
        tbl_label.set_backstroke(BLACK, 3)
        tbl_label.next_to(partial_table, DOWN, buff=0.15)

        # 3) Transformer silhouette (bottom-left)
        layers = VGroup()
        widths = [1.6, 1.2, 0.8, 0.5]
        for i, w in enumerate(widths):
            rect = Rectangle(
                width=w, height=0.28,
                stroke_color=MODEL_COLOR, stroke_width=1.5,
                fill_color=interpolate_color(MODEL_COLOR, BLACK, 0.7),
                fill_opacity=0.5,
            )
            rect.shift(DOWN * i * 0.38)
            layers.add(rect)
        transformer = VGroup(*layers)
        transformer.move_to(DOWN * 2 + LEFT * 4)

        mdl_label = Text("powerful model", font_size=16, color=MODEL_COLOR)
        mdl_label.set_backstroke(BLACK, 3)
        mdl_label.next_to(transformer, DOWN, buff=0.15)

        # 4) Timeline arrow (bottom-right)
        arrow_line = Arrow(LEFT * 1.2, RIGHT * 1.2, color=TIME_COLOR, stroke_width=2.5)
        tick_marks = VGroup()
        for t in np.linspace(-1.0, 1.0, 5):
            tick = Line(UP * 0.1, DOWN * 0.1, stroke_color=TIME_COLOR, stroke_width=1.5)
            tick.move_to(np.array([t, 0, 0]))
            tick_marks.add(tick)
        timeline = VGroup(arrow_line, tick_marks)
        timeline.move_to(DOWN * 2 + RIGHT * 4)

        time_label = Text("enough training time", font_size=16, color=TIME_COLOR)
        time_label.set_backstroke(BLACK, 3)
        time_label.next_to(timeline, DOWN, buff=0.15)

        # ── Beat 1: Fade in all four objects at corners (~2.5 s) ──
        self.play(
            FadeIn(equation_obj, shift=RIGHT * 0.3 + DOWN * 0.3),
            FadeIn(eq_label, shift=UP * 0.1),
            FadeIn(partial_table, shift=LEFT * 0.3 + DOWN * 0.3),
            FadeIn(tbl_label, shift=UP * 0.1),
            FadeIn(transformer, shift=RIGHT * 0.3 + UP * 0.3),
            FadeIn(mdl_label, shift=UP * 0.1),
            FadeIn(timeline, shift=LEFT * 0.3 + UP * 0.3),
            FadeIn(time_label, shift=UP * 0.1),
            run_time=2.0,
        )
        self.wait(0.5)
        # cumulative ≈ 2.5 s

        # ── Beat 2: Top pair converges to upper-center (~3.0 s) ───
        self.play(
            equation_obj.animate.scale(0.6).move_to(UP * 1.1 + LEFT * 0.6),
            eq_label.animate.scale(0.6).move_to(UP * 0.45 + LEFT * 0.6),
            partial_table.animate.scale(0.6).move_to(UP * 1.1 + RIGHT * 0.6),
            tbl_label.animate.scale(0.6).move_to(UP * 0.45 + RIGHT * 0.6),
            run_time=1.5,
        )

        # ── Beat 3: Bottom pair converges to lower-center ────────
        self.play(
            transformer.animate.scale(0.6).move_to(DOWN * 0.6 + LEFT * 0.6),
            mdl_label.animate.scale(0.6).move_to(DOWN * 1.25 + LEFT * 0.6),
            timeline.animate.scale(0.6).move_to(DOWN * 0.6 + RIGHT * 0.6),
            time_label.animate.scale(0.6).move_to(DOWN * 1.25 + RIGHT * 0.6),
            run_time=1.5,
        )
        # cumulative ≈ 5.5 s

        # ── Beat 4: Recipe card border assembles around all four ──
        assembled = VGroup(
            equation_obj, partial_table, transformer, timeline,
            eq_label, tbl_label, mdl_label, time_label,
        )
        card_border = SurroundingRectangle(
            assembled, color=CARD_COLOR, stroke_width=2.5, buff=0.35,
            corner_radius=0.15,
        )
        card_title = Text("Experimental Recipe", font_size=26, color=CARD_COLOR)
        card_title.set_backstroke(BLACK, 5)
        card_title.next_to(card_border, UP, buff=0.2)

        self.play(
            ShowCreation(card_border),
            FadeIn(card_title, shift=DOWN * 0.15),
            run_time=1.5,
        )
        self.wait(0.5)
        # cumulative ≈ 7.5 s

        # ── Beat 5: Misconception reject — "just memorization?" ──
        # A ghost label slides in and gets crossed out
        misconception = Text("just memorization?", font_size=24, color=GREY_B)
        misconception.set_backstroke(BLACK, 3)
        misconception.next_to(card_border, DOWN, buff=0.5)

        self.play(FadeIn(misconception, shift=UP * 0.3), run_time=0.8)

        # Strike-through cross
        cross_a = Line(
            misconception.get_corner(UL) + LEFT * 0.05 + UP * 0.05,
            misconception.get_corner(DR) + RIGHT * 0.05 + DOWN * 0.05,
            stroke_color=REJECT_COLOR, stroke_width=3.5,
        )
        cross_b = Line(
            misconception.get_corner(DL) + LEFT * 0.05 + DOWN * 0.05,
            misconception.get_corner(UR) + RIGHT * 0.05 + UP * 0.05,
            stroke_color=REJECT_COLOR, stroke_width=3.5,
        )
        self.play(
            ShowCreation(cross_a),
            ShowCreation(cross_b),
            run_time=0.8,
        )
        self.wait(0.3)
        self.play(
            FadeOut(misconception),
            FadeOut(cross_a),
            FadeOut(cross_b),
            run_time=0.6,
        )
        # cumulative ≈ 10.0 s

        # ── Beat 6: Final hold — subtle glow pulse + camera push ──
        card_border._pulse_t = 0.0

        def pulse_border(m, dt):
            m._pulse_t += dt
            m.set_stroke(
                opacity=0.7 + 0.3 * np.sin(m._pulse_t * 2.5)
            )

        card_border.add_updater(pulse_border)

        self.play(
            self.frame.animate.scale(0.93).move_to(UP * 0.15),
            run_time=2.0,
        )
        # cumulative ≈ 12.0 s

        self.wait(0.523)
        # cumulative ≈ 12.523 s
