from manimlib import *
import numpy as np


class Seg400_c6_s4(Scene):
    """
    Limitations-callout: microscope-vs-landscape split frame with a
    shattering bridge, making the scope limitation (synthetic-only
    datasets) feel physical and intuitive.
    Target duration: 26.240 s
    """

    def construct(self):
        # ── color language ────────────────────────────────────────
        PETRI_COLOR = TEAL_C
        MICRO_COLOR = BLUE_C
        LANDSCAPE_COLOR = GREEN_C
        BRIDGE_COLOR = YELLOW
        WARN_COLOR = RED_C
        AXIS_COLOR = GREY_A
        TOKEN_COLOR = BLUE_B

        self.camera.background_rgba = [0, 0, 0, 1]

        # ══════════════════════════════════════════════════════════
        # BEAT 1  Prior diagram → petri dish  (0 → ~6.5 s)
        # ══════════════════════════════════════════════════════════
        # Continuity anchor: morph inherited ≠ symbol + curves from c6-s3
        # into a petri dish containing symbolic tokens

        # Stylised remnants of prior segment: two fading curves + ≠
        left_curve = FunctionGraph(
            lambda x: 0.4 * np.exp(-2 * (x - 1.5) ** 2) + 0.15,
            x_range=(-1.5, 4.5), color=TEAL_C, stroke_width=2.5,
        ).shift(LEFT * 2.5 + UP * 0.3)
        right_curve = FunctionGraph(
            lambda x: 0.9 / (1 + np.exp(-0.4 * (x - 3))) * 0.6,
            x_range=(-1.5, 4.5), color=YELLOW, stroke_width=2.5,
        ).shift(RIGHT * 1.5 + UP * 0.3)
        neq = Tex(r"\neq", font_size=72, color=RED_C)
        neq.set_backstroke(BLACK, 4)

        inherited = VGroup(left_curve, right_curve, neq)
        self.add(inherited)
        self.wait(0.3)

        # Petri dish: circular outline
        petri = Circle(radius=2.0, stroke_color=PETRI_COLOR, stroke_width=3)
        petri.set_fill(TEAL_E, opacity=0.08)

        # Symbolic tokens inside the dish
        token_symbols = ["+", "=", "mod", "x²", "σ", "∘", "π"]
        tokens = VGroup()
        rng = np.random.RandomState(7)
        for i, sym in enumerate(token_symbols):
            t = Text(sym, font_size=24, color=TOKEN_COLOR)
            t.set_backstroke(BLACK, 3)
            angle = i * TAU / len(token_symbols)
            r = 0.6 + rng.uniform(0, 0.8)
            t.move_to(np.array([r * np.cos(angle), r * np.sin(angle), 0]))
            tokens.add(t)

        petri_label = Text("synthetic symbolic data", font_size=20, color=PETRI_COLOR)
        petri_label.set_backstroke(BLACK, 3)
        petri_label.next_to(petri, DOWN, buff=0.25)

        # Morph inherited curves into petri dish
        self.play(
            ReplacementTransform(left_curve, petri),
            FadeOut(right_curve),
            FadeOut(neq),
            run_time=2.0,
        )
        self.play(
            LaggedStartMap(FadeIn, tokens, lag_ratio=0.1, shift=UP * 0.1),
            run_time=1.8,
        )
        self.play(FadeIn(petri_label, shift=UP * 0.1), run_time=0.7)
        self.wait(0.4)
        # cumul ≈ 5.2 s

        # ══════════════════════════════════════════════════════════
        # BEAT 2  Grow microscope around petri dish  (5.2 → ~10.5 s)
        # ══════════════════════════════════════════════════════════

        # Microscope barrel: tall rectangle above the dish
        barrel = RoundedRectangle(
            width=0.9, height=2.8, corner_radius=0.08,
            stroke_color=MICRO_COLOR, stroke_width=2.5,
        )
        barrel.set_fill(BLUE_E, opacity=0.12)
        barrel.next_to(petri, UP, buff=0.05)

        # Eyepiece: small rectangle on top of barrel
        eyepiece = RoundedRectangle(
            width=1.4, height=0.5, corner_radius=0.06,
            stroke_color=MICRO_COLOR, stroke_width=2,
        )
        eyepiece.set_fill(BLUE_E, opacity=0.08)
        eyepiece.next_to(barrel, UP, buff=0.0)

        # Stage clips: two small lines on sides of the dish
        clip_l = Line(
            petri.get_left() + LEFT * 0.3,
            petri.get_left() + RIGHT * 0.15,
            stroke_color=GREY_A, stroke_width=3,
        )
        clip_r = Line(
            petri.get_right() + RIGHT * 0.3,
            petri.get_right() + LEFT * 0.15,
            stroke_color=GREY_A, stroke_width=3,
        )

        micro_label = Text("extraordinary resolution", font_size=18, color=MICRO_COLOR)
        micro_label.set_backstroke(BLACK, 3)
        micro_label.next_to(eyepiece, RIGHT, buff=0.25)

        self.play(
            GrowFromCenter(barrel),
            GrowFromCenter(eyepiece),
            run_time=1.8,
        )
        self.play(
            ShowCreation(clip_l),
            ShowCreation(clip_r),
            run_time=0.6,
        )
        self.play(FadeIn(micro_label, shift=LEFT * 0.1), run_time=0.7)

        # Subtle shimmer on tokens to show "high resolution"
        self.play(
            tokens.animate.set_opacity(0.4),
            run_time=0.5,
        )
        self.play(
            tokens.animate.set_opacity(1.0),
            run_time=0.5,
        )
        self.wait(0.4)
        # cumul ≈ 9.7 s

        # ══════════════════════════════════════════════════════════
        # BEAT 3  Split frame: microscope left, landscape right
        #         with bridge that shatters  (9.7 → ~26.24 s)
        # ══════════════════════════════════════════════════════════

        # Group everything microscope-related and shift left
        micro_group = VGroup(
            petri, tokens, petri_label, barrel, eyepiece,
            clip_l, clip_r, micro_label,
        )

        # Right panel: landscape panorama (natural language / vision icons)
        landscape_frame = RoundedRectangle(
            width=5.0, height=5.5, corner_radius=0.12,
            stroke_color=LANDSCAPE_COLOR, stroke_width=2,
        )
        landscape_frame.set_fill(GREEN_E, opacity=0.05)
        landscape_frame.shift(RIGHT * 3.5)

        # Scatter of "real-world" domain icons
        real_symbols = ["NLP", "IMG", "ASR", "LLM", "RL", "CV"]
        real_tokens = VGroup()
        for i, sym in enumerate(real_symbols):
            t = Text(sym, font_size=22, color=LANDSCAPE_COLOR)
            t.set_backstroke(BLACK, 3)
            row = i // 3
            col = i % 3
            t.move_to(RIGHT * (2.2 + col * 1.1) + UP * (1.0 - row * 1.5))
            real_tokens.add(t)

        landscape_label = Text("natural language / vision", font_size=20, color=LANDSCAPE_COLOR)
        landscape_label.set_backstroke(BLACK, 3)
        landscape_label.next_to(landscape_frame, DOWN, buff=0.25)

        # Dividing line
        divider = DashedLine(
            UP * 3.5, DOWN * 3.5,
            color=GREY_B, stroke_width=1.5, dash_length=0.12,
        )

        # Animate the split
        self.play(
            micro_group.animate.shift(LEFT * 3.0).scale(0.62),
            run_time=2.0,
        )
        self.play(
            ShowCreation(divider),
            FadeIn(landscape_frame, shift=LEFT * 0.3),
            run_time=1.2,
        )
        self.play(
            LaggedStartMap(FadeIn, real_tokens, lag_ratio=0.08, shift=DOWN * 0.1),
            FadeIn(landscape_label, shift=UP * 0.1),
            run_time=1.5,
        )
        # cumul ≈ 14.4 s

        # ── Bridge between the two panels ──
        bridge_start = micro_group.get_right() + RIGHT * 0.1
        bridge_end = landscape_frame.get_left() + LEFT * 0.1
        bridge_mid = (bridge_start + bridge_end) / 2

        bridge_segments = VGroup()
        n_segs = 8
        for i in range(n_segs):
            t0 = i / n_segs
            t1 = (i + 1) / n_segs
            p0 = bridge_start + (bridge_end - bridge_start) * t0
            p1 = bridge_start + (bridge_end - bridge_start) * t1
            seg = Line(p0, p1, stroke_color=BRIDGE_COLOR, stroke_width=3)
            bridge_segments.add(seg)

        bridge_label = Text("transfer?", font_size=22, color=BRIDGE_COLOR)
        bridge_label.set_backstroke(BLACK, 4)
        bridge_label.next_to(bridge_mid, UP, buff=0.2)

        self.play(
            LaggedStartMap(ShowCreation, bridge_segments, lag_ratio=0.1),
            run_time=1.5,
        )
        self.play(FadeIn(bridge_label, shift=DOWN * 0.1), run_time=0.7)
        self.wait(0.5)
        # cumul ≈ 17.1 s

        # ── Shatter the bridge ──
        caveat_text = Text(
            "requires care",
            font_size=28, color=WARN_COLOR,
        )
        caveat_text.set_backstroke(BLACK, 5)
        caveat_text.move_to(bridge_mid + DOWN * 0.3)

        # Animate segments flying apart
        shatter_anims = []
        for i, seg in enumerate(bridge_segments):
            direction = UP if i % 2 == 0 else DOWN
            offset = direction * (0.5 + 0.3 * rng.random()) + RIGHT * (rng.random() - 0.5) * 0.4
            shatter_anims.append(
                seg.animate.shift(offset).set_stroke(opacity=0.0).rotate(
                    (rng.random() - 0.5) * PI * 0.5
                )
            )

        self.play(
            *shatter_anims,
            FadeOut(bridge_label, shift=UP * 0.2),
            run_time=1.5,
        )
        self.play(
            FadeIn(caveat_text, scale=1.3),
            run_time=1.0,
        )
        # cumul ≈ 19.6 s

        # ── Emphasis: warning box around caveat ──
        warn_box = SurroundingRectangle(
            caveat_text, color=WARN_COLOR, stroke_width=2.5, buff=0.2,
        )
        warn_box.set_fill(RED_E, opacity=0.08)

        self.play(ShowCreation(warn_box), run_time=0.8)
        self.wait(0.4)
        # cumul ≈ 20.8 s

        # ── Summary text at bottom ──
        summary = Text(
            "synthetic data ≠ natural benchmarks",
            font_size=22, color=WHITE,
        )
        summary.set_backstroke(BLACK, 4)
        summary.to_edge(DOWN, buff=0.4)

        self.play(FadeIn(summary, shift=UP * 0.15), run_time=1.0)
        # cumul ≈ 21.8 s

        # ── Pulse the warning + dim the landscape panel ──
        caveat_text._pulse_t = 0.0

        def pulse_warn(m, dt):
            m._pulse_t += dt
            m.set_opacity(0.75 + 0.25 * np.sin(m._pulse_t * 3))

        caveat_text.add_updater(pulse_warn)

        self.play(
            landscape_frame.animate.set_stroke(opacity=0.3),
            real_tokens.animate.set_opacity(0.35),
            landscape_label.animate.set_opacity(0.4),
            run_time=1.5,
        )
        # cumul ≈ 23.3 s

        # ── Camera pulls in to emphasize the gap ──
        self.play(
            self.frame.animate.scale(0.92).move_to(bridge_mid + DOWN * 0.15),
            run_time=2.0,
        )
        # cumul ≈ 25.3 s

        # Final hold
        self.wait(0.94)
        # cumul ≈ 26.24 s
