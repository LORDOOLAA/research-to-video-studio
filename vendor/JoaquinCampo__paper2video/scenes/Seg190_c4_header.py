from manimlib import *
import numpy as np


class Seg190_c4_header(Scene):
    """
    Results-plot: dual-axis plot showing compute-for-data tradeoff.
    Three training-fraction curves converge to the same accuracy ceiling
    but diverge in optimization time — then a naive mental model is
    introduced and struck through.
    Target duration: 16.747 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        FRAC_80 = BLUE_C
        FRAC_50 = YELLOW
        FRAC_30 = GREEN_C
        AXIS_COLOR = GREY_A
        NAIVE_COLOR = GREY_C
        CEILING_COLOR = WHITE

        self.camera.background_rgba = [0, 0, 0, 1]

        # ════════════════════════════════════════════════════════
        # BEAT 1 – Question text morphs into x-axis label + axes
        # ≈ 4.5 s
        # ════════════════════════════════════════════════════════

        question = Text(
            "What controls the length of that delay?",
            font_size=28,
            color=WHITE,
        )
        question.set_backstroke(BLACK, 5)
        question.move_to(ORIGIN)

        self.play(FadeIn(question, shift=UP * 0.2), run_time=1.0)
        self.wait(0.6)
        # cumulative ≈ 1.6 s

        # Build axes off-screen, morph question into x-label
        axes = Axes(
            x_range=(0, 5000, 1000),
            y_range=(0, 1.05, 0.2),
            width=10,
            height=5,
            axis_config=dict(
                stroke_color=AXIS_COLOR,
                stroke_width=2,
            ),
        )
        axes.shift(DOWN * 0.3)

        x_label = Text("Optimization steps", font_size=22, color=GREY_B)
        x_label.next_to(axes.x_axis, DOWN, buff=0.35)
        y_label = Text("Validation accuracy", font_size=22, color=GREY_B)
        y_label.next_to(axes.y_axis, LEFT, buff=0.35).shift(UP * 0.5)

        frac_label = Text("Training Fraction", font_size=22, color=GREY_B)
        frac_label.move_to(x_label)

        self.play(
            ReplacementTransform(question, frac_label),
            run_time=1.2,
        )
        self.play(
            FadeIn(axes, shift=UP * 0.15),
            FadeIn(y_label, shift=RIGHT * 0.1),
            ReplacementTransform(frac_label, x_label),
            run_time=1.4,
        )
        self.wait(0.3)
        # cumulative ≈ 4.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Three accuracy curves converge to same ceiling
        # ≈ 7.0 s
        # ════════════════════════════════════════════════════════

        CEILING = 0.95

        def acc_curve(x, delay, steepness):
            """Sigmoid rising to CEILING with configurable delay."""
            return CEILING / (1.0 + np.exp(-steepness * (x - delay)))

        # frac 0.8: fast rise, frac 0.5: medium, frac 0.3: slow
        configs = [
            (FRAC_80, "80%", 800, 0.005),
            (FRAC_50, "50%", 2000, 0.003),
            (FRAC_30, "30%", 3500, 0.0025),
        ]

        curves = []
        labels = []
        for color, name, delay, steep in configs:
            fn = lambda x, d=delay, s=steep: acc_curve(x, d, s)
            graph = axes.get_graph(fn, x_range=(0, 5000), color=color)
            graph.set_stroke(width=3)
            curves.append(graph)

            lbl = Text(name, font_size=18, color=color)
            lbl.set_backstroke(BLACK, 4)
            # position label near tail of each curve
            lbl.next_to(axes.c2p(4800, fn(4800)), RIGHT, buff=0.15)
            labels.append(lbl)

        # Ceiling dashed line
        ceiling_line = DashedLine(
            axes.c2p(0, CEILING),
            axes.c2p(5000, CEILING),
            dash_length=0.12,
            color=CEILING_COLOR,
        )
        ceiling_line.set_stroke(width=1.5, opacity=0.5)
        ceiling_label = Text("ceiling", font_size=16, color=CEILING_COLOR)
        ceiling_label.set_backstroke(BLACK, 4)
        ceiling_label.set_opacity(0.7)
        ceiling_label.next_to(axes.c2p(5000, CEILING), UR, buff=0.1)

        # Draw curves sequentially: fast → medium → slow
        self.play(
            ShowCreation(curves[0]),
            run_time=1.5,
        )
        self.play(FadeIn(labels[0], shift=LEFT * 0.1), run_time=0.4)
        # cumulative ≈ 6.4 s

        self.play(
            ShowCreation(curves[1]),
            run_time=1.5,
        )
        self.play(FadeIn(labels[1], shift=LEFT * 0.1), run_time=0.4)
        # cumulative ≈ 8.3 s

        self.play(
            ShowCreation(curves[2]),
            run_time=1.8,
        )
        self.play(FadeIn(labels[2], shift=LEFT * 0.1), run_time=0.4)
        # cumulative ≈ 10.5 s

        # Reveal ceiling line
        self.play(
            ShowCreation(ceiling_line),
            FadeIn(ceiling_label, shift=DOWN * 0.1),
            run_time=0.7,
        )
        self.wait(0.3)
        # cumulative ≈ 11.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Naive mental model ghost: "less data → worse"
        # ≈ 5.247 s
        # ════════════════════════════════════════════════════════

        # Dashed gray line sloping downward = naive expectation
        naive_line = DashedLine(
            axes.c2p(500, 0.92),
            axes.c2p(4500, 0.35),
            dash_length=0.15,
            color=NAIVE_COLOR,
        )
        naive_line.set_stroke(width=2.5, opacity=0.6)

        naive_label = Text("Naive model", font_size=18, color=NAIVE_COLOR)
        naive_label.set_backstroke(BLACK, 4)
        naive_label.set_opacity(0.7)
        naive_label.next_to(axes.c2p(4500, 0.35), DR, buff=0.12)

        naive_sub = Text(
            '"less data → worse accuracy"',
            font_size=16,
            color=NAIVE_COLOR,
        )
        naive_sub.set_backstroke(BLACK, 4)
        naive_sub.set_opacity(0.6)
        naive_sub.next_to(naive_label, DOWN, buff=0.1)

        self.play(
            FadeIn(naive_line, shift=LEFT * 0.2),
            FadeIn(naive_label, shift=LEFT * 0.1),
            run_time=1.2,
        )
        self.play(FadeIn(naive_sub, shift=UP * 0.1), run_time=0.6)
        self.wait(0.3)
        # cumulative ≈ 13.6 s

        # Strike through the naive line — red cross
        cross_a = Line(
            axes.c2p(1500, 0.8),
            axes.c2p(3500, 0.45),
            color=RED,
            stroke_width=5,
        )
        cross_b = Line(
            axes.c2p(1500, 0.45),
            axes.c2p(3500, 0.8),
            color=RED,
            stroke_width=5,
        )

        self.play(
            ShowCreation(cross_a),
            ShowCreation(cross_b),
            naive_line.animate.set_opacity(0.2),
            naive_label.animate.set_opacity(0.25),
            naive_sub.animate.set_opacity(0.25),
            run_time=1.0,
        )
        # cumulative ≈ 14.6 s

        # Camera push into the convergence region
        self.play(
            self.frame.animate.scale(0.92).move_to(
                axes.c2p(3500, 0.6)
            ),
            run_time=1.5,
        )
        # cumulative ≈ 16.1 s

        self.wait(0.647)
        # cumulative ≈ 16.747 s
