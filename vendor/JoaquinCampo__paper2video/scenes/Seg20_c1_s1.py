from manimlib import *
import numpy as np


class Seg20_c1_s1(Scene):
    """
    Concept-intro: living loss-curve timeline showing the dramatic
    temporal gap between memorization and generalization (grokking).
    Target duration: 23.829 s
    """

    def construct(self):
        # ── color language ────────────────────────────────────
        TRAIN_COLOR = BLUE_C
        TEST_COLOR = YELLOW
        GAP_COLOR = RED_C
        AXIS_COLOR = GREY_A

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── ACT 1  Setup — build coordinate system (0 → ~5 s) ────
        # Start with a small "seed" curve that we morph into full axes
        seed_curve = ParametricCurve(
            lambda t: np.array([t, 1.2 * np.exp(-0.4 * t), 0]),
            t_range=(0, 6, 0.1),
            stroke_color=TRAIN_COLOR,
            stroke_width=3,
        )
        seed_curve.set_height(2.5).center()
        self.add(seed_curve)  # present from c1-header end-state

        # Full axes
        axes = Axes(
            x_range=(0, 100, 20),
            y_range=(0, 1.1, 0.2),
            width=11,
            height=5,
            axis_config=dict(
                stroke_color=AXIS_COLOR,
                stroke_width=2,
            ),
        )
        axes.shift(DOWN * 0.4)

        x_label = Text("Epoch", font_size=24, color=GREY_B)
        x_label.next_to(axes.x_axis, DOWN, buff=0.35)
        y_label = Text("Loss", font_size=24, color=GREY_B)
        y_label.next_to(axes.y_axis, LEFT, buff=0.35).shift(UP * 0.5)

        # Morph seed curve → axes  (visual continuity principle)
        self.play(
            ReplacementTransform(seed_curve, axes),
            run_time=2.0,
        )
        self.play(
            FadeIn(x_label, shift=UP * 0.15),
            FadeIn(y_label, shift=RIGHT * 0.15),
            run_time=1.0,
        )
        self.wait(0.5)
        # cumulative ≈ 3.5 s

        # ── ACT 2  Training curve traces rapidly down (3.5 → ~9 s) ─
        # Training loss: drops quickly from 1.0 to near 0 in first ~15 epochs
        def train_loss(x):
            return np.clip(np.exp(-0.35 * x), 0.02, 1.0)

        train_graph = axes.get_graph(
            train_loss,
            x_range=(0, 100),
            color=TRAIN_COLOR,
        )
        train_graph.set_stroke(width=3)

        train_label = Text("train", font_size=22, color=TRAIN_COLOR)
        train_label.set_backstroke(BLACK, 4)
        train_label.next_to(axes.c2p(25, train_loss(25)), UP, buff=0.2)

        # Trace the curve with ShowCreation — eye follows the draw
        self.play(
            ShowCreation(train_graph),
            run_time=2.5,
        )
        self.play(FadeIn(train_label, shift=DOWN * 0.1), run_time=0.7)

        # Quick flash to emphasise fast memorisation
        fast_brace = Brace(
            Line(axes.c2p(0, 0), axes.c2p(15, 0)),
            DOWN,
            buff=0.1,
            color=TRAIN_COLOR,
        )
        fast_text = Text("memorizes fast", font_size=20, color=TRAIN_COLOR)
        fast_text.set_backstroke(BLACK, 4)
        fast_text.next_to(fast_brace, DOWN, buff=0.12)

        self.play(
            FadeIn(fast_brace, shift=UP * 0.1),
            FadeIn(fast_text, shift=UP * 0.1),
            run_time=1.0,
        )
        self.wait(0.8)
        # cumulative ≈ 8.5 s

        # ── ACT 3  Temporal gap & grokking reveal (8.5 → ~23.83 s) ─

        # Test loss: stays high for a long time, then suddenly drops
        def test_loss(x):
            # Flat plateau at ~0.9 until epoch ~75, then sharp drop
            return 0.9 / (1.0 + np.exp(0.4 * (x - 80))) + 0.05

        test_graph_plateau = axes.get_graph(
            test_loss,
            x_range=(0, 55),
            color=TEST_COLOR,
        )
        test_graph_plateau.set_stroke(width=3)

        test_label = Text("test", font_size=22, color=TEST_COLOR)
        test_label.set_backstroke(BLACK, 4)
        test_label.next_to(axes.c2p(30, 0.92), UP, buff=0.15)

        # Draw test curve plateau
        self.play(
            ShowCreation(test_graph_plateau),
            FadeIn(test_label, shift=DOWN * 0.1),
            run_time=2.0,
        )

        # Dashed "now" line
        now_line = DashedLine(
            axes.c2p(55, 0),
            axes.c2p(55, 1.05),
            color=GREY_B,
            stroke_width=1.5,
            dash_length=0.1,
        )
        now_text = Text("now", font_size=18, color=GREY_B)
        now_text.set_backstroke(BLACK, 3)
        now_text.next_to(now_line, UP, buff=0.1)

        self.play(
            ShowCreation(now_line),
            FadeIn(now_text, shift=DOWN * 0.1),
            run_time=0.8,
        )
        self.wait(0.5)
        # cumulative ≈ 11.8 s

        # ── Stretch the epoch axis rightward to reveal the long plateau ──
        # Fade out the brace from Act 2
        self.play(
            FadeOut(fast_brace, shift=DOWN * 0.1),
            FadeOut(fast_text, shift=DOWN * 0.1),
            run_time=0.6,
        )

        # Extend test curve further along plateau
        test_graph_extended = axes.get_graph(
            test_loss,
            x_range=(0, 75),
            color=TEST_COLOR,
        )
        test_graph_extended.set_stroke(width=3)

        # Move "now" line further right
        now_line_target = DashedLine(
            axes.c2p(75, 0),
            axes.c2p(75, 1.05),
            color=GREY_B,
            stroke_width=1.5,
            dash_length=0.1,
        )
        now_text_target = Text("now", font_size=18, color=GREY_B)
        now_text_target.set_backstroke(BLACK, 3)
        now_text_target.next_to(now_line_target, UP, buff=0.1)

        self.play(
            ReplacementTransform(test_graph_plateau, test_graph_extended),
            Transform(now_line, now_line_target),
            Transform(now_text, now_text_target),
            run_time=2.0,
        )
        self.wait(0.5)
        # cumulative ≈ 14.9 s

        # ── Gap brace — physically measure the temporal gap ──
        gap_brace = Brace(
            Line(axes.c2p(15, 0), axes.c2p(75, 0)),
            DOWN,
            buff=0.1,
            color=GAP_COLOR,
        )
        gap_label = Text("appears stuck", font_size=22, color=GAP_COLOR)
        gap_label.set_backstroke(BLACK, 4)
        gap_label.next_to(gap_brace, DOWN, buff=0.12)

        self.play(
            FadeIn(gap_brace, shift=UP * 0.1),
            FadeIn(gap_label, shift=UP * 0.1),
            run_time=1.2,
        )
        self.wait(1.0)
        # cumulative ≈ 17.1 s

        # ── Finally — test loss drops! The "grokking" moment ──
        test_graph_full = axes.get_graph(
            test_loss,
            x_range=(0, 100),
            color=TEST_COLOR,
        )
        test_graph_full.set_stroke(width=3)

        # Remove "now" helpers
        self.play(
            FadeOut(now_line),
            FadeOut(now_text),
            ReplacementTransform(test_graph_extended, test_graph_full),
            run_time=2.0,
        )

        # Update test label position to end of curve
        test_label_target = Text("test", font_size=22, color=TEST_COLOR)
        test_label_target.set_backstroke(BLACK, 4)
        test_label_target.next_to(axes.c2p(100, test_loss(100)), RIGHT, buff=0.15)

        self.play(
            Transform(test_label, test_label_target),
            run_time=0.6,
        )
        # cumulative ≈ 19.7 s

        # ── GROKKING title ──
        # Swap gap label for the concept name
        grok_title = Text("GROKKING", font_size=40, color=WHITE)
        grok_title.set_backstroke(BLACK, 5)
        grok_title.next_to(gap_brace, DOWN, buff=0.12)

        self.play(
            FadeTransform(gap_label, grok_title),
            run_time=1.2,
        )

        # Subtle pulse updater on grok title to keep it alive
        grok_title._pulse_t = 0.0

        def pulse(m, dt):
            m._pulse_t += dt
            m.set_opacity(0.85 + 0.15 * np.sin(m._pulse_t * 3))

        grok_title.add_updater(pulse)

        self.wait(1.5)
        # cumulative ≈ 22.4 s

        # ── Closing hold — camera pushes in slightly on the gap ──
        self.play(
            self.frame.animate.scale(0.92).move_to(
                axes.c2p(50, 0.45)
            ),
            run_time=1.429,
        )
        # cumulative ≈ 23.829 s
