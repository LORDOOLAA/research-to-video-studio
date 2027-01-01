from manimlib import *
import numpy as np


class Seg170_c3_recap(Scene):
    """
    Chapter 3 recap: three distilled takeaways on a timeline strip.
    1) Memorization happens FAST (training curve steep drop)
    2) Generalization is DELAYED (validation plateau then late drop)
    3) The delay is REPRODUCIBLE (multi-seed curve overlay)
    Target duration: 10.517 s
    """

    def construct(self):
        # ── palette ───────────────────────────────────────────
        TRAIN_COLOR = GREEN_C
        VAL_COLOR = RED_C
        AXIS_COLOR = GREY_A
        FAST_COLOR = GREEN_C
        DELAYED_COLOR = YELLOW
        REPRO_COLOR = BLUE_C
        STRIP_COLOR = GREY_D

        self.camera.background_rgba = [0, 0, 0, 1]

        # ════════════════════════════════════════════════════════
        # Setup: shared axes (small, top-left) for curve references
        # ════════════════════════════════════════════════════════

        axes = Axes(
            x_range=(0, 2000, 500),
            y_range=(0, 1.05, 0.2),
            width=5,
            height=2.8,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=1.5),
        )
        axes.to_corner(UL, buff=0.6)

        def train_acc(x):
            return 0.1 + 0.88 / (1.0 + np.exp(-0.008 * (x - 400)))

        def val_acc(x):
            base = 0.10 + 0.02 * np.sin(x * 0.005)
            if x > 1400:
                base += 0.85 / (1.0 + np.exp(-0.015 * (x - 1700)))
            return min(base, 0.98)

        train_graph = axes.get_graph(train_acc, x_range=(0, 2000), color=TRAIN_COLOR)
        train_graph.set_stroke(width=2.5)
        val_graph = axes.get_graph(val_acc, x_range=(0, 2000), color=VAL_COLOR)
        val_graph.set_stroke(width=2.5)

        # ── timeline strip (horizontal bar across bottom) ─────
        strip = Rectangle(width=11, height=0.08, fill_color=STRIP_COLOR,
                          fill_opacity=0.6, stroke_width=0)
        strip.move_to(DOWN * 2.5)

        # Three icon positions along the strip
        pos_1 = strip.get_left() + RIGHT * 1.8
        pos_2 = strip.get_center()
        pos_3 = strip.get_right() + LEFT * 1.8

        # ════════════════════════════════════════════════════════
        # BEAT 1 – "Memorization happens FAST"
        # Camera pulls back, highlight steep training curve drop
        # ≈ 3.8 s
        # ════════════════════════════════════════════════════════

        # Start zoomed on axes, then pull back to reveal strip
        self.frame.move_to(axes.get_center())
        self.frame.set_height(5)

        self.play(
            FadeIn(axes, shift=UP * 0.1),
            ShowCreation(train_graph),
            run_time=1.2,
        )
        # cumulative ≈ 1.2 s

        # Highlight box around the steep initial drop (epoch 0–800)
        steep_region = SurroundingRectangle(
            VGroup(
                Dot(axes.c2p(0, 0.1), radius=0.01),
                Dot(axes.c2p(800, 0.97), radius=0.01),
            ),
            color=FAST_COLOR,
            buff=0.08,
            stroke_width=2.5,
        )

        fast_label = Text("FAST", font_size=28, color=FAST_COLOR, weight=BOLD)
        fast_label.set_backstroke(BLACK, 5)
        fast_label.next_to(steep_region, RIGHT, buff=0.2)

        self.play(ShowCreation(steep_region), run_time=0.6)
        self.play(FadeIn(fast_label, shift=LEFT * 0.1), run_time=0.4)
        # cumulative ≈ 2.2 s

        # Pull camera back to reveal full canvas + strip
        self.play(
            self.frame.animate.set_height(8.5).move_to(ORIGIN),
            FadeIn(strip),
            run_time=1.2,
        )
        # cumulative ≈ 3.4 s

        # Icon 1: small fast-forward triangle at pos_1
        icon_1 = Triangle(fill_color=FAST_COLOR, fill_opacity=0.9,
                          stroke_width=0).scale(0.3)
        icon_1.rotate(-PI / 2)  # point right
        icon_1.move_to(pos_1 + UP * 0.6)
        label_1 = Text("Memorization\nis fast", font_size=18,
                        color=FAST_COLOR, t2w={"fast": BOLD})
        label_1.set_backstroke(BLACK, 4)
        label_1.next_to(icon_1, DOWN, buff=0.15)
        dot_1 = Dot(pos_1, radius=0.08, color=FAST_COLOR)

        self.play(
            GrowFromCenter(icon_1),
            FadeIn(label_1, shift=UP * 0.1),
            GrowFromCenter(dot_1),
            run_time=0.5,
        )
        self.wait(0.1)
        # cumulative ≈ 4.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – "Generalization is DELAYED"
        # Show validation curve with long plateau then late drop
        # ≈ 3.5 s
        # ════════════════════════════════════════════════════════

        self.play(ShowCreation(val_graph), run_time=1.2)
        # cumulative ≈ 5.2 s

        # Highlight the plateau portion (800–1400)
        plateau_region = SurroundingRectangle(
            VGroup(
                Dot(axes.c2p(400, 0.08), radius=0.01),
                Dot(axes.c2p(1400, 0.14), radius=0.01),
            ),
            color=DELAYED_COLOR,
            buff=0.06,
            stroke_width=2.5,
        )

        delayed_label = Text("DELAYED", font_size=28, color=DELAYED_COLOR,
                             weight=BOLD)
        delayed_label.set_backstroke(BLACK, 5)
        delayed_label.next_to(plateau_region, DOWN, buff=0.15)

        self.play(
            ShowCreation(plateau_region),
            FadeIn(delayed_label, shift=UP * 0.1),
            run_time=0.8,
        )
        # cumulative ≈ 6.0 s

        # Icon 2: hourglass-like shape (two triangles) at pos_2
        tri_top = Triangle(fill_color=DELAYED_COLOR, fill_opacity=0.9,
                           stroke_width=0).scale(0.22)
        tri_top.rotate(PI)
        tri_bot = Triangle(fill_color=DELAYED_COLOR, fill_opacity=0.9,
                           stroke_width=0).scale(0.22)
        tri_bot.next_to(tri_top, DOWN, buff=0.02)
        icon_2 = VGroup(tri_top, tri_bot)
        icon_2.move_to(pos_2 + UP * 0.6)

        label_2 = Text("Generalization\nis delayed", font_size=18,
                        color=DELAYED_COLOR, t2w={"delayed": BOLD})
        label_2.set_backstroke(BLACK, 4)
        label_2.next_to(icon_2, DOWN, buff=0.15)
        dot_2 = Dot(pos_2, radius=0.08, color=DELAYED_COLOR)

        self.play(
            GrowFromCenter(icon_2),
            FadeIn(label_2, shift=UP * 0.1),
            GrowFromCenter(dot_2),
            run_time=0.6,
        )
        self.wait(0.1)
        # cumulative ≈ 6.7 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 – "Reproducible, not a fluke"
        # Multi-seed overlay on val curve, then third icon
        # ≈ 3.817 s
        # ════════════════════════════════════════════════════════

        # Fade out highlight boxes to declutter
        self.play(
            FadeOut(steep_region), FadeOut(fast_label),
            FadeOut(plateau_region), FadeOut(delayed_label),
            run_time=0.5,
        )
        # cumulative ≈ 7.2 s

        # Multi-seed validation curves (slightly shifted copies)
        seed_curves = VGroup()
        rng = np.random.RandomState(42)
        for i in range(4):
            shift_x = rng.uniform(-80, 80)
            shift_y = rng.uniform(-0.015, 0.015)

            def seed_val(x, sx=shift_x, sy=shift_y):
                base = 0.10 + sy + 0.02 * np.sin((x + sx) * 0.005)
                if x > (1400 + sx):
                    base += 0.85 / (1.0 + np.exp(-0.015 * (x - 1700 - sx)))
                return min(max(base, 0.0), 0.98)

            c = axes.get_graph(seed_val, x_range=(0, 2000),
                               color=VAL_COLOR)
            c.set_stroke(width=1.5, opacity=0.45)
            seed_curves.add(c)

        self.play(
            *[ShowCreation(c) for c in seed_curves],
            run_time=1.2,
        )
        # cumulative ≈ 8.4 s

        # Icon 3: stack of horizontal lines (≈ reproducibility)
        bars = VGroup()
        for j in range(3):
            bar = Rectangle(width=0.5, height=0.06, fill_color=REPRO_COLOR,
                            fill_opacity=0.8, stroke_width=0)
            bar.shift(UP * j * 0.14)
            bars.add(bar)
        icon_3 = bars
        icon_3.move_to(pos_3 + UP * 0.6)

        label_3 = Text("Reproducible\nphenomenon", font_size=18,
                        color=REPRO_COLOR, t2w={"Reproducible": BOLD})
        label_3.set_backstroke(BLACK, 4)
        label_3.next_to(icon_3, DOWN, buff=0.15)
        dot_3 = Dot(pos_3, radius=0.08, color=REPRO_COLOR)

        self.play(
            GrowFromCenter(icon_3),
            FadeIn(label_3, shift=UP * 0.1),
            GrowFromCenter(dot_3),
            run_time=0.6,
        )
        # cumulative ≈ 9.0 s

        # Connect dots on the strip with a glowing line
        connector = Line(dot_1.get_center(), dot_3.get_center(),
                         stroke_color=WHITE, stroke_width=2, stroke_opacity=0.5)
        self.play(ShowCreation(connector), run_time=0.6)
        # cumulative ≈ 9.6 s

        # Gentle camera push toward right to frame bridge-to-c4
        self.play(
            self.frame.animate.shift(RIGHT * 0.4),
            run_time=0.7,
        )
        # cumulative ≈ 10.3 s

        self.wait(0.217)
        # cumulative ≈ 10.517 s
