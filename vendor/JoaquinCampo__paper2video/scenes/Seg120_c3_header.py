from manimlib import *
import numpy as np


class Seg120_c3_header(Scene):
    """
    Results-plot: progressive dual-curve reveal on shared axes.
    Training curve rises fast → false success → flat validation curve
    contradicts it → bracketed plateau ready for grokking jump.
    Target duration: 14.955 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        TRAIN_COLOR = BLUE_C
        VAL_COLOR = YELLOW
        AXIS_COLOR = GREY_A
        SUCCESS_COLOR = GREEN_C
        PLATEAU_COLOR = RED_C

        self.camera.background_rgba = [0, 0, 0, 1]

        # ════════════════════════════════════════════════════════
        # BEAT 1 – Build axes + title from c2-bridge-to-c3 anchor
        # ≈ 3.5 s
        # ════════════════════════════════════════════════════════

        axes = Axes(
            x_range=(0, 2000, 500),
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
        y_label = Text("Accuracy", font_size=22, color=GREY_B)
        y_label.next_to(axes.y_axis, LEFT, buff=0.35).shift(UP * 0.5)

        seg_title = Text("Modular Division Training", font_size=30, color=WHITE)
        seg_title.set_backstroke(BLACK, 5)
        seg_title.to_edge(UP, buff=0.45)

        # Axes fade in from center (continuity from c2-bridge-to-c3)
        self.play(
            FadeIn(axes, shift=UP * 0.2),
            FadeIn(seg_title, shift=DOWN * 0.15),
            run_time=1.8,
        )
        self.play(
            FadeIn(x_label, shift=UP * 0.1),
            FadeIn(y_label, shift=RIGHT * 0.1),
            run_time=0.8,
        )
        self.wait(0.4)
        # cumulative ≈ 3.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Training curve traces steeply up → success vibe
        # ≈ 4.5 s
        # ════════════════════════════════════════════════════════

        def train_acc(x):
            # Steep sigmoid: near 0.1 at x=0, reaches ~0.98 by x=800
            return 0.1 + 0.88 / (1.0 + np.exp(-0.008 * (x - 400)))

        train_graph = axes.get_graph(
            train_acc,
            x_range=(0, 2000),
            color=TRAIN_COLOR,
        )
        train_graph.set_stroke(width=3)

        train_label = Text("Train acc", font_size=20, color=TRAIN_COLOR)
        train_label.set_backstroke(BLACK, 4)
        train_label.next_to(axes.c2p(1400, train_acc(1400)), UP, buff=0.2)

        self.play(ShowCreation(train_graph), run_time=2.5)
        self.play(FadeIn(train_label, shift=DOWN * 0.1), run_time=0.6)
        # cumulative ≈ 6.1 s

        # ── Green glow pulse + checkmark for false success ──
        checkmark = Text("✓", font_size=36, color=SUCCESS_COLOR)
        checkmark.set_backstroke(BLACK, 4)
        checkmark.next_to(axes.c2p(1000, 0.98), UR, buff=0.15)

        self.play(
            GrowFromCenter(checkmark),
            train_graph.animate.set_stroke(color=SUCCESS_COLOR, width=5),
            run_time=0.8,
        )
        self.play(
            train_graph.animate.set_stroke(color=TRAIN_COLOR, width=3),
            run_time=0.6,
        )
        # cumulative ≈ 7.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Validation curve contradicts: flat near chance
        # ≈ 4.5 s
        # ════════════════════════════════════════════════════════

        def val_acc(x):
            # Flat near chance (~0.1) with tiny noise-like drift
            return 0.10 + 0.02 * np.sin(x * 0.005)

        val_graph = axes.get_graph(
            val_acc,
            x_range=(0, 2000),
            color=VAL_COLOR,
        )
        val_graph.set_stroke(width=3)

        val_label = Text("Val acc", font_size=20, color=VAL_COLOR)
        val_label.set_backstroke(BLACK, 4)
        val_label.next_to(axes.c2p(1400, val_acc(1400)), DOWN, buff=0.2)

        # Fade out the checkmark first
        self.play(FadeOut(checkmark, shift=UP * 0.2), run_time=0.4)

        self.play(
            ShowCreation(val_graph),
            run_time=2.5,
        )
        self.play(FadeIn(val_label, shift=UP * 0.1), run_time=0.6)
        self.wait(0.3)
        # cumulative ≈ 11.3 s

        # ════════════════════════════════════════════════════════
        # BEAT 4 – Bracket the plateau + hold for next segment
        # ≈ 3.655 s
        # ════════════════════════════════════════════════════════

        # Brace spanning the validation plateau region
        plateau_brace = Brace(
            Line(axes.c2p(800, 0), axes.c2p(2000, 0)),
            DOWN,
            buff=0.1,
            color=PLATEAU_COLOR,
        )
        plateau_text = Text("stuck at chance", font_size=20, color=PLATEAU_COLOR)
        plateau_text.set_backstroke(BLACK, 4)
        plateau_text.next_to(plateau_brace, DOWN, buff=0.12)

        self.play(
            FadeIn(plateau_brace, shift=UP * 0.1),
            FadeIn(plateau_text, shift=UP * 0.1),
            run_time=1.2,
        )
        # cumulative ≈ 12.5 s

        # Subtle camera push toward the gap for dramatic hold
        self.play(
            self.frame.animate.scale(0.93).move_to(
                axes.c2p(1200, 0.5)
            ),
            run_time=1.5,
        )
        # cumulative ≈ 14.0 s

        self.wait(0.955)
        # cumulative ≈ 14.955 s
