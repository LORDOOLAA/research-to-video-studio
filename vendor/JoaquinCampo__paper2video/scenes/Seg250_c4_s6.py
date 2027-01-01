from manimlib import *
import numpy as np


class Seg250_c4_s6(Scene):
    """
    Limitations-callout: contrast a successful generalisation curve with a
    permanently-memorising one (harder polynomial-like task).  Time-passage
    and lock metaphors dramatise that grokking is NOT guaranteed.
    Target duration: 21.248 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        TRAIN_COLOR = BLUE_C
        TEST_OK_COLOR = GREEN_C
        TEST_FAIL_COLOR = ORANGE
        LOCK_COLOR = RED_C
        AXIS_COLOR = GREY_A
        BADGE_COLOR = RED

        self.camera.background_rgba = [0, 0, 0, 1]

        # ════════════════════════════════════════════════════════
        # BEAT 1 – Prior success thumbnail shrinks to top-left
        # ≈ 4.0 s
        # ════════════════════════════════════════════════════════

        # Build a small "success" plot — the mixed-op that DID grok
        mini_axes = Axes(
            x_range=(0, 100, 25),
            y_range=(0, 1.1, 0.5),
            width=5,
            height=2.8,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=1.5),
        )

        def success_train(x):
            return np.clip(np.exp(-0.3 * x), 0.02, 1.0)

        def success_test(x):
            return 0.9 / (1.0 + np.exp(0.35 * (x - 75))) + 0.05

        s_train = mini_axes.get_graph(success_train, x_range=(0, 100), color=TRAIN_COLOR)
        s_train.set_stroke(width=2.5)
        s_test = mini_axes.get_graph(success_test, x_range=(0, 100), color=TEST_OK_COLOR)
        s_test.set_stroke(width=2.5)

        success_group = VGroup(mini_axes, s_train, s_test)
        success_group.center()

        check = Tex(r"\checkmark", font_size=48, color=GREEN_C)
        check.next_to(success_group, UR, buff=0.15)
        success_group.add(check)

        label_ok = Text("mixed-op", font_size=18, color=GREY_B)
        label_ok.set_backstroke(BLACK, 4)
        label_ok.next_to(success_group, DOWN, buff=0.15)
        success_group.add(label_ok)

        self.add(success_group)

        # Scale down and slide to top-left corner
        self.play(
            success_group.animate.scale(0.35).move_to(LEFT * 5.0 + UP * 3.0),
            run_time=1.8,
        )
        self.wait(0.2)
        # cumulative ≈ 2.0 s

        # Thin border around the mini-plot to "frame" it as done
        border = SurroundingRectangle(
            success_group, buff=0.08, color=GREEN_C, stroke_width=1.5
        )
        self.play(ShowCreation(border), run_time=0.6)
        success_group.add(border)

        # "But..." intro text
        but_text = Text("But not every task groks.", font_size=30, color=WHITE)
        but_text.set_backstroke(BLACK, 5)
        but_text.move_to(UP * 1.0)

        self.play(FadeIn(but_text, shift=UP * 0.2), run_time=1.0)
        self.wait(0.4)
        # cumulative ≈ 4.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Harder task: polynomial-op with difficulty badge + plot
        # ≈ 7.5 s
        # ════════════════════════════════════════════════════════

        # Fade intro text
        self.play(FadeOut(but_text, shift=UP * 0.2), run_time=0.6)
        # cumulative ≈ 4.6 s

        # Polynomial icon
        poly_tex = Tex(r"p(x, y)", font_size=40, color=WHITE)
        poly_tex.set_backstroke(BLACK, 5)
        poly_tex.move_to(UP * 2.8 + RIGHT * 0.5)

        # Difficulty badge
        badge_rect = RoundedRectangle(
            width=2.2, height=0.55, corner_radius=0.15,
            fill_color=BADGE_COLOR, fill_opacity=0.25,
            stroke_color=BADGE_COLOR, stroke_width=2,
        )
        badge_label = Text("harder task", font_size=18, color=BADGE_COLOR)
        badge_label.set_backstroke(BLACK, 4)
        badge_label.move_to(badge_rect)
        badge = VGroup(badge_rect, badge_label)
        badge.next_to(poly_tex, RIGHT, buff=0.3)

        self.play(
            FadeIn(poly_tex, shift=DOWN * 0.15),
            FadeIn(badge, shift=LEFT * 0.2),
            run_time=1.0,
        )
        # cumulative ≈ 5.6 s

        # Full-size dual-axis plot
        axes = Axes(
            x_range=(0, 5000, 1000),
            y_range=(0, 1.1, 0.2),
            width=9.5,
            height=4.2,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=2),
        )
        axes.shift(DOWN * 0.7)

        x_label = Text("Optimization steps", font_size=20, color=GREY_B)
        x_label.next_to(axes.x_axis, DOWN, buff=0.3)
        y_label = Text("Loss", font_size=20, color=GREY_B)
        y_label.next_to(axes.y_axis, LEFT, buff=0.3).shift(UP * 0.4)

        self.play(
            FadeIn(axes, shift=UP * 0.15),
            FadeIn(x_label, shift=UP * 0.1),
            FadeIn(y_label, shift=RIGHT * 0.1),
            run_time=1.2,
        )
        # cumulative ≈ 6.8 s

        # Train curve: drops normally
        def poly_train(x):
            return np.clip(np.exp(-0.0012 * x), 0.03, 1.0)

        train_graph = axes.get_graph(poly_train, x_range=(0, 5000), color=TRAIN_COLOR)
        train_graph.set_stroke(width=3)

        train_lbl = Text("train", font_size=20, color=TRAIN_COLOR)
        train_lbl.set_backstroke(BLACK, 4)
        train_lbl.next_to(axes.c2p(2500, poly_train(2500)), UP, buff=0.15)

        self.play(ShowCreation(train_graph), run_time=1.8)
        self.play(FadeIn(train_lbl, shift=DOWN * 0.1), run_time=0.4)
        # cumulative ≈ 9.0 s

        # Legend labels
        test_lbl = Text("test", font_size=20, color=TEST_FAIL_COLOR)
        test_lbl.set_backstroke(BLACK, 4)
        test_lbl.next_to(axes.c2p(4800, 0.82), RIGHT, buff=0.15)

        # cumulative after next beat

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Test loss flatlines while clock spins
        # ≈ 9.748 s
        # ════════════════════════════════════════════════════════

        # Test loss: NEVER drops — flatlines at high value
        def poly_test(x):
            # slight wobble but no generalisation
            return 0.80 + 0.04 * np.sin(x * 0.003) + 0.02 * np.cos(x * 0.007)

        # Animate test curve in segments to build tension
        seg_count = 4
        seg_len = 5000 // seg_count
        prev_test = None

        for i in range(seg_count):
            x_end = seg_len * (i + 1)
            test_seg = axes.get_graph(
                poly_test, x_range=(0, x_end), color=TEST_FAIL_COLOR,
            )
            test_seg.set_stroke(width=3)

            if prev_test is None:
                self.play(ShowCreation(test_seg), run_time=1.2)
            else:
                self.play(
                    ReplacementTransform(prev_test, test_seg),
                    run_time=0.9,
                )
            prev_test = test_seg

        self.play(FadeIn(test_lbl, shift=LEFT * 0.1), run_time=0.4)
        # cumulative ≈ 9.0 + 1.2 + 0.9*3 + 0.4 = 13.3 s

        # Clock face — time is passing but nothing changes
        clock_center = axes.c2p(2500, 0.45)
        clock_face = Circle(
            radius=0.55, stroke_color=GREY_B, stroke_width=2,
            fill_color=BLACK, fill_opacity=0.8,
        )
        clock_face.move_to(clock_center)

        # Hour marks
        hour_marks = VGroup()
        for angle in np.arange(0, TAU, TAU / 12):
            mark = Line(
                clock_center + 0.42 * np.array([np.cos(angle), np.sin(angle), 0]),
                clock_center + 0.50 * np.array([np.cos(angle), np.sin(angle), 0]),
                stroke_color=GREY_B, stroke_width=1.5,
            )
            hour_marks.add(mark)

        hand = Line(
            clock_center, clock_center + UP * 0.38,
            stroke_color=WHITE, stroke_width=2.5,
        )
        hand_pivot = clock_center

        self.play(
            FadeIn(clock_face),
            FadeIn(hour_marks),
            FadeIn(hand),
            run_time=0.6,
        )
        # cumulative ≈ 13.9 s

        # Spin the clock hand — time marches on
        self.play(
            Rotate(hand, -TAU * 2, about_point=hand_pivot),
            run_time=2.5,
            rate_func=linear,
        )
        # cumulative ≈ 16.4 s

        # Flatline label
        flatline = Text("NEVER GENERALIZES", font_size=22, color=LOCK_COLOR)
        flatline.set_backstroke(BLACK, 5)
        flatline.next_to(axes.c2p(3500, 0.92), UP, buff=0.15)

        self.play(
            FadeIn(flatline, shift=DOWN * 0.1),
            FadeOut(clock_face),
            FadeOut(hour_marks),
            FadeOut(hand),
            run_time=1.0,
        )
        # cumulative ≈ 17.4 s

        # Lock icon — padlock from simple shapes
        lock_body = RoundedRectangle(
            width=0.6, height=0.45, corner_radius=0.06,
            fill_color=LOCK_COLOR, fill_opacity=0.35,
            stroke_color=LOCK_COLOR, stroke_width=2,
        )
        lock_shackle = Arc(
            start_angle=0, angle=PI,
            radius=0.2, stroke_color=LOCK_COLOR, stroke_width=2.5,
        )
        lock_shackle.next_to(lock_body, UP, buff=-0.02)
        lock_icon = VGroup(lock_body, lock_shackle)
        lock_icon.move_to(axes.c2p(4600, 0.55))

        self.play(FadeIn(lock_icon, scale=1.3), run_time=0.6)
        # cumulative ≈ 18.0 s

        # Caveat text at bottom
        caveat = Text(
            "Delayed generalization is not guaranteed.",
            font_size=24, color=WHITE,
        )
        caveat.set_backstroke(BLACK, 5)
        caveat.next_to(axes, DOWN, buff=0.6)

        self.play(FadeIn(caveat, shift=UP * 0.15), run_time=1.0)
        # cumulative ≈ 19.0 s

        # Camera push-in on the failure region
        self.play(
            self.frame.animate.scale(0.93).move_to(axes.c2p(3000, 0.5)),
            run_time=1.5,
        )
        # cumulative ≈ 20.5 s

        self.wait(0.748)
        # cumulative ≈ 21.248 s
