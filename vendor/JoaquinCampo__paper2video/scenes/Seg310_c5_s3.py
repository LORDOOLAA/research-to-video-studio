from manimlib import *
import numpy as np


class Seg310_c5_s3(Scene):
    """
    Mechanism-flow: optimization noise navigates loss landscape,
    learning-rate slider in a narrow sensitive band.
    Target duration: 22.379 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        GOLD = "#FFD700"
        TEAL = "#2EC4B6"
        CORAL = "#FF6B6B"
        FLAT_BLUE = "#63B3ED"
        DEEP_BLUE = "#2B6CB0"

        rng = np.random.RandomState(42)

        # ════════════════════════════════════════════════════════
        # BEAT 1 – Loss landscape with ball in narrow basin
        # Continuity: inherit landscape notion from c5-s2 compression
        # ≈ 7.5 s
        # ════════════════════════════════════════════════════════

        # Loss landscape curve: two basins — one narrow-sharp, one wide-flat
        landscape = ParametricCurve(
            lambda t: np.array([
                t,
                0.35 * np.sin(3.2 * t) * np.exp(-0.5 * (t + 1.2) ** 2)
                + 0.12 * np.cos(1.8 * t)
                - 0.7 * np.exp(-2.0 * (t - 2.0) ** 2)
                - 0.30 * np.exp(-8.0 * (t + 1.5) ** 2)
                + 0.15,
                0,
            ]),
            t_range=(-4.5, 4.5, 0.02),
            stroke_color=WHITE,
            stroke_width=2.5,
        )
        landscape.move_to(UP * 0.3)

        # Sample the curve to find basin positions
        # Narrow basin ~x=-1.5, wide flat basin ~x=2.0
        narrow_x = -1.5
        wide_x = 2.0

        def landscape_y(x):
            t = x
            return (
                0.35 * np.sin(3.2 * t) * np.exp(-0.5 * (t + 1.2) ** 2)
                + 0.12 * np.cos(1.8 * t)
                - 0.7 * np.exp(-2.0 * (t - 2.0) ** 2)
                - 0.30 * np.exp(-8.0 * (t + 1.5) ** 2)
                + 0.15
            ) + 0.3  # account for move_to offset

        ball = Dot(radius=0.12, color=GOLD, fill_opacity=1.0)
        ball.move_to(np.array([narrow_x, landscape_y(narrow_x) + 0.14, 0]))

        # Labels for basins
        narrow_label = Text("sharp\nminimum", font_size=16, color=CORAL)
        narrow_label.move_to(np.array([narrow_x, landscape_y(narrow_x) - 0.6, 0]))
        wide_label = Text("flat\nminimum", font_size=16, color=TEAL)
        wide_label.move_to(np.array([wide_x, landscape_y(wide_x) - 0.6, 0]))

        loss_title = Text("Loss Landscape", font_size=24, color=WHITE)
        loss_title.set_backstroke(BLACK, 5)
        loss_title.to_edge(UP, buff=0.4)

        self.play(
            ShowCreation(landscape),
            FadeIn(loss_title, shift=DOWN * 0.15),
            run_time=1.8,
        )
        self.play(
            FadeIn(ball, scale=0.5),
            FadeIn(narrow_label, shift=UP * 0.1),
            FadeIn(wide_label, shift=UP * 0.1),
            run_time=1.0,
        )
        # cumulative ≈ 2.8 s

        # Small Gaussian noise cloud around ball
        noise_dots = VGroup()
        for _ in range(12):
            d = Dot(radius=0.03, color=GOLD, fill_opacity=0.4)
            offset = rng.randn(2) * 0.25
            d.move_to(ball.get_center() + np.array([offset[0], offset[1], 0]))
            noise_dots.add(d)

        self.play(
            LaggedStart(
                *[FadeIn(d, scale=0.3) for d in noise_dots],
                lag_ratio=0.08,
            ),
            run_time=0.8,
        )
        # cumulative ≈ 3.6 s

        # Noise cloud pulses (expand / contract)
        self.play(
            noise_dots.animate.scale(1.6, about_point=ball.get_center()),
            run_time=0.7,
        )
        self.play(
            noise_dots.animate.scale(1 / 1.6, about_point=ball.get_center()),
            run_time=0.7,
        )
        # cumulative ≈ 5.0 s

        # Ball shakes free from narrow basin → rolls to wide flat basin
        # Intermediate: ball lifts up out of narrow basin
        ridge_x = 0.0
        ridge_y = landscape_y(ridge_x) + 0.14

        self.play(
            ball.animate.move_to(np.array([ridge_x, ridge_y + 0.3, 0])),
            noise_dots.animate.move_to(np.array([ridge_x, ridge_y + 0.3, 0])),
            run_time=1.0,
        )
        # Ball settles into wide flat basin
        target_pos = np.array([wide_x, landscape_y(wide_x) + 0.14, 0])
        self.play(
            ball.animate.move_to(target_pos),
            noise_dots.animate.move_to(target_pos).set_opacity(0.2),
            run_time=1.2,
            rate_func=rush_into,
        )
        # cumulative ≈ 7.2 s

        self.wait(0.3)
        # cumulative ≈ 7.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Noise cloud pulses, ball escapes → flat basin
        # highlight the flat basin as the "generalizable" one
        # ≈ 5.5 s
        # ════════════════════════════════════════════════════════

        # Highlight the flat basin with a glow rectangle underneath
        flat_glow = Rectangle(
            width=2.8, height=0.5,
            fill_color=TEAL, fill_opacity=0.15,
            stroke_width=0,
        )
        flat_glow.move_to(np.array([wide_x, landscape_y(wide_x) - 0.1, 0]))

        gen_label = Text("generalizable", font_size=20, color=TEAL, weight="BOLD")
        gen_label.set_backstroke(BLACK, 4)
        gen_label.next_to(flat_glow, DOWN, buff=0.35)

        # Cross out the narrow basin label
        sharp_cross = Cross(narrow_label, stroke_color=RED, stroke_width=[0, 4, 0])

        self.play(
            FadeIn(flat_glow),
            FadeIn(gen_label, shift=UP * 0.1),
            ShowCreation(sharp_cross),
            run_time=1.2,
        )
        # cumulative ≈ 8.7 s

        # Fade out noise dots cleanly
        self.play(FadeOut(noise_dots), run_time=0.5)
        # cumulative ≈ 9.2 s

        # Brief pulse on ball
        self.play(
            ball.animate.scale(1.5).set_color(WHITE),
            run_time=0.3,
        )
        self.play(
            ball.animate.scale(1 / 1.5).set_color(GOLD),
            run_time=0.3,
        )
        # cumulative ≈ 9.8 s

        # Summary text for beat
        noise_text = Text("noise → flatter basins", font_size=22, color=GOLD)
        noise_text.set_backstroke(BLACK, 4)
        noise_text.to_edge(UP, buff=0.4)

        self.play(
            FadeOut(loss_title, shift=UP * 0.2),
            FadeIn(noise_text, shift=DOWN * 0.15),
            run_time=0.8,
        )
        # cumulative ≈ 10.6 s

        self.wait(0.4)
        # cumulative ≈ 11.0 s

        # Shrink landscape scene to upper portion
        landscape_group = VGroup(
            landscape, ball, narrow_label, wide_label,
            flat_glow, gen_label, sharp_cross, noise_text,
        )
        self.play(
            landscape_group.animate.scale(0.55).to_edge(UP, buff=0.3),
            run_time=1.0,
        )
        # cumulative ≈ 12.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Learning-rate slider with sensitive band
        # ≈ 10.379 s
        # ════════════════════════════════════════════════════════

        # Slider bar
        slider_w = 7.0
        slider_y = -1.5
        slider_bar = Line(
            np.array([-slider_w / 2, slider_y, 0]),
            np.array([slider_w / 2, slider_y, 0]),
            stroke_color=GREY_A,
            stroke_width=4,
        )

        # Endpoint labels
        low_label = Text("low η", font_size=18, color=FLAT_BLUE)
        low_label.next_to(slider_bar.get_start(), DOWN, buff=0.25)
        high_label = Text("high η", font_size=18, color=CORAL)
        high_label.next_to(slider_bar.get_end(), DOWN, buff=0.25)

        # Sensitive band (green zone in the middle)
        band_left = -0.8
        band_right = 0.8
        sweet_band = Rectangle(
            width=band_right - band_left,
            height=0.35,
            fill_color=TEAL,
            fill_opacity=0.3,
            stroke_color=TEAL,
            stroke_width=1.5,
        )
        sweet_band.move_to(np.array([(band_left + band_right) / 2, slider_y, 0]))

        band_label = Text("sweet spot", font_size=16, color=TEAL)
        band_label.next_to(sweet_band, UP, buff=0.15)

        # Failure zone labels
        fail_low = Text("underfitting", font_size=15, color=FLAT_BLUE)
        fail_low.move_to(np.array([-slider_w / 4 - 0.3, slider_y + 0.5, 0]))
        fail_high = Text("divergence", font_size=15, color=CORAL)
        fail_high.move_to(np.array([slider_w / 4 + 0.3, slider_y + 0.5, 0]))

        # Knob
        knob = Dot(radius=0.18, color=GOLD, fill_opacity=1.0)
        knob.move_to(np.array([-slider_w / 2 + 0.3, slider_y, 0]))

        slider_title = Text("Learning Rate", font_size=22, color=WHITE)
        slider_title.set_backstroke(BLACK, 4)
        slider_title.move_to(np.array([0, slider_y - 1.0, 0]))

        # Draw slider with grow-from-center
        self.play(
            GrowFromCenter(slider_bar),
            run_time=0.8,
        )
        self.play(
            FadeIn(low_label, shift=UP * 0.1),
            FadeIn(high_label, shift=UP * 0.1),
            FadeIn(slider_title, shift=UP * 0.1),
            FadeIn(knob, scale=0.5),
            run_time=0.7,
        )
        # cumulative ≈ 13.5 s

        # Show failure zone: knob at low end → underfitting text appears
        self.play(FadeIn(fail_low, shift=DOWN * 0.1), run_time=0.5)
        # Flash knob red briefly for failure
        self.play(
            knob.animate.set_color(FLAT_BLUE),
            run_time=0.3,
        )
        # cumulative ≈ 14.3 s

        # Slide knob to high end → divergence
        self.play(
            knob.animate.move_to(np.array([slider_w / 2 - 0.3, slider_y, 0])),
            run_time=1.2,
            rate_func=smooth,
        )
        self.play(
            knob.animate.set_color(CORAL),
            FadeIn(fail_high, shift=DOWN * 0.1),
            run_time=0.5,
        )
        # cumulative ≈ 16.0 s

        # Slide knob to sweet spot
        self.play(
            knob.animate.move_to(np.array([0, slider_y, 0])).set_color(GOLD),
            run_time=1.2,
            rate_func=smooth,
        )
        # cumulative ≈ 17.2 s

        # Reveal the sweet band
        self.play(
            FadeIn(sweet_band),
            FadeIn(band_label, shift=DOWN * 0.1),
            run_time=0.8,
        )
        # cumulative ≈ 18.0 s

        # Pulse the sweet band to emphasize sensitivity
        self.play(
            sweet_band.animate.set_fill(opacity=0.55),
            run_time=0.5,
        )
        self.play(
            sweet_band.animate.set_fill(opacity=0.3),
            run_time=0.5,
        )
        # cumulative ≈ 19.0 s

        # Fade failure labels to grey, bold the sweet spot
        self.play(
            fail_low.animate.set_opacity(0.3),
            fail_high.animate.set_opacity(0.3),
            band_label.animate.set_color(WHITE),
            run_time=0.8,
        )
        # cumulative ≈ 19.8 s

        # Summary overlay text
        summary = Text(
            "sensitive band → optimal generalization",
            font_size=22, color=GOLD,
        )
        summary.set_backstroke(BLACK, 5)
        summary.to_edge(DOWN, buff=0.4)
        self.play(FadeIn(summary, shift=UP * 0.2), run_time=0.8)
        # cumulative ≈ 20.6 s

        # Gentle camera push toward center
        self.play(
            self.frame.animate.scale(0.92).move_to(DOWN * 0.5),
            run_time=1.5,
        )
        # cumulative ≈ 22.1 s

        self.wait(0.279)
        # cumulative ≈ 22.379 s
