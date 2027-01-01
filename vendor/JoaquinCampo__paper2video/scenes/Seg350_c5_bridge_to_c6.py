from manimlib import *
import numpy as np


class Seg350_c5_bridge_to_c6(Scene):
    """
    Transition-bridge: reframe c5 recap as a critically inspected scope map.
    A magnifying lens frames the recap board, a vertical divider splits
    confirmed findings (left, stable) from open questions (right, vibrating),
    bridging into chapter 6 evidence.
    Target duration: 5.547 s
    """

    def construct(self):
        # ── palette ──────────────────────────────────────────────
        BOARD_COLOR = GREY_B
        LENS_COLOR = WHITE
        DIVIDER_COLOR = GREY_A
        SHOWN_COLOR = GREEN_C
        OPEN_COLOR = YELLOW
        ARROW_COLOR = YELLOW

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Beat 1: Recap board floats to center (~1.2 s) ────────
        findings = [
            "reg → grokking",
            "noise → threshold",
            "compute sensitivity",
        ]
        board_texts = VGroup()
        for f in findings:
            t = Text(f, font_size=20, color=GREY_A)
            t.set_backstroke(BLACK, 3)
            board_texts.add(t)
        board_texts.arrange(DOWN, buff=0.25, aligned_edge=LEFT)

        board_border = SurroundingRectangle(
            board_texts, color=BOARD_COLOR, stroke_width=2,
            buff=0.3, corner_radius=0.1,
        )
        recap_board = VGroup(board_texts, board_border)
        recap_board.move_to(LEFT * 3)

        self.add(recap_board)

        self.play(
            recap_board.animate.move_to(ORIGIN),
            board_border.animate.set_stroke(opacity=0.4),
            run_time=1.0,
        )
        self.wait(0.2)
        # cumulative ≈ 1.2 s

        # ── Beat 2: Magnifying lens + vertical divider (~1.5 s) ──
        lens_radius = 2.2
        lens_circle = Circle(
            radius=lens_radius,
            stroke_color=LENS_COLOR, stroke_width=2.5,
            fill_opacity=0,
        )
        lens_circle.move_to(ORIGIN)

        divider = Line(
            UP * lens_radius * 0.85,
            DOWN * lens_radius * 0.85,
            stroke_color=DIVIDER_COLOR, stroke_width=1.5,
        )

        self.play(
            ShowCreation(lens_circle),
            run_time=0.8,
        )
        self.play(
            ShowCreation(divider),
            run_time=0.5,
        )
        self.wait(0.2)
        # cumulative ≈ 2.7 s

        # ── Beat 3: Left column "Shown" + confirmed labels (~1.3 s) ──
        shown_header = Text("Shown", font_size=22, color=SHOWN_COLOR, weight=BOLD)
        shown_header.set_backstroke(BLACK, 4)
        shown_header.move_to(LEFT * 1.1 + UP * 1.5)

        confirmed_labels = VGroup()
        for f in findings:
            lbl = Text(f, font_size=16, color=SHOWN_COLOR)
            lbl.set_backstroke(BLACK, 3)
            confirmed_labels.add(lbl)
        confirmed_labels.arrange(DOWN, buff=0.2, aligned_edge=LEFT)
        confirmed_labels.next_to(shown_header, DOWN, buff=0.3)
        confirmed_labels.align_to(shown_header, LEFT)

        # Fade out original board text, replace with colored confirmed text
        self.play(
            FadeOut(board_texts),
            FadeOut(board_border),
            FadeIn(shown_header, shift=DOWN * 0.1),
            LaggedStart(
                *[FadeIn(lbl, shift=RIGHT * 0.15) for lbl in confirmed_labels],
                lag_ratio=0.15,
            ),
            run_time=1.1,
        )
        self.wait(0.2)
        # cumulative ≈ 4.0 s

        # ── Beat 4: Right column "Open" + vibrating questions + arrow (~1.547 s) ──
        open_header = Text("Open", font_size=22, color=OPEN_COLOR, weight=BOLD)
        open_header.set_backstroke(BLACK, 4)
        open_header.move_to(RIGHT * 1.1 + UP * 1.5)

        questions = ["causality?", "scale?", "curriculum?"]
        question_labels = VGroup()
        for q in questions:
            ql = Text(q, font_size=16, color=OPEN_COLOR)
            ql.set_backstroke(BLACK, 3)
            question_labels.add(ql)
        question_labels.arrange(DOWN, buff=0.2, aligned_edge=LEFT)
        question_labels.next_to(open_header, DOWN, buff=0.3)
        question_labels.align_to(open_header, LEFT)

        # Forward arrow
        fwd_arrow = Arrow(
            RIGHT * 3.5 + DOWN * 0.3,
            RIGHT * 5.0 + DOWN * 0.3,
            stroke_color=ARROW_COLOR, stroke_width=4, buff=0,
        )
        ch6_label = Text("ch 6", font_size=20, color=ARROW_COLOR)
        ch6_label.set_backstroke(BLACK, 3)
        ch6_label.next_to(fwd_arrow, UP, buff=0.1)

        self.play(
            FadeIn(open_header, shift=DOWN * 0.1),
            LaggedStart(
                *[FadeIn(ql, shift=LEFT * 0.15) for ql in question_labels],
                lag_ratio=0.15,
            ),
            run_time=0.7,
        )

        # Vibrate open questions with a quick jitter pulse
        self.play(
            *[ql.animate.shift(RIGHT * 0.06) for ql in question_labels],
            rate_func=there_and_back,
            run_time=0.25,
        )

        self.play(
            GrowArrow(fwd_arrow),
            FadeIn(ch6_label, shift=DOWN * 0.1),
            run_time=0.5,
        )
        # cumulative ≈ 5.45 s

        self.wait(0.097)
        # cumulative ≈ 5.547 s
