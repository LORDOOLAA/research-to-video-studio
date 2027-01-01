from manimlib import *
import numpy as np


class Seg180_c3_bridge_to_c4(Scene):
    """
    Transition-bridge: oscillate the memorization–generalization gap on a
    recap timeline to debunk the fixed-delay myth, plant empty factor-slots
    as Chapter 4 promises, and hand off rightward.
    Target duration: 5.803 s
    """

    def construct(self):
        # ── color language ──────────────────────────────────────
        TRAIN_COLOR = BLUE_C
        VAL_COLOR = GREEN_C
        MARKER_COLOR = YELLOW
        GAP_AMBER = "#F0A030"
        GAP_TEAL = TEAL_C
        SLOT_COLOR = GREY_B
        ARROW_COLOR = YELLOW

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Build recap timeline ────────────────────────────────
        axis_len = 9.0
        axis = Line(
            LEFT * axis_len / 2, RIGHT * axis_len / 2,
            stroke_color=GREY_B, stroke_width=2,
        )
        axis.shift(DOWN * 0.3)
        axis_label = Text("training steps", font_size=16, color=GREY_A)
        axis_label.set_backstroke(BLACK, 3)
        axis_label.next_to(axis, DOWN, buff=0.15)

        # Training and validation curves (simple bezier-ish polylines)
        n_pts = 60
        xs = np.linspace(-axis_len / 2, axis_len / 2, n_pts)

        def loss_curve(xs, base, decay, noise_seed=0):
            rng = np.random.RandomState(noise_seed)
            ys = base * np.exp(-decay * (xs - xs[0])) + 0.3
            ys += rng.normal(0, 0.02, len(xs))
            return ys

        train_ys = loss_curve(xs, 2.5, 0.4, noise_seed=42)
        val_ys = loss_curve(xs, 2.5, 0.28, noise_seed=7)

        def make_curve(xs, ys, color):
            pts = [np.array([x, y + axis.get_center()[1] + 0.3, 0]) for x, y in zip(xs, ys)]
            curve = VMobject(stroke_color=color, stroke_width=2.5)
            curve.set_points_smoothly(pts)
            return curve

        train_curve = make_curve(xs, train_ys, TRAIN_COLOR)
        val_curve = make_curve(xs, val_ys, VAL_COLOR)

        # Memorization and generalization markers
        mem_x = 0.5
        gen_x_init = 2.5

        mem_marker = Triangle(
            stroke_color=MARKER_COLOR, stroke_width=2,
            fill_color=MARKER_COLOR, fill_opacity=0.3,
        )
        mem_marker.set_height(0.3)
        mem_marker.move_to(axis.get_center() + RIGHT * mem_x + UP * 0.35)

        gen_marker = Triangle(
            stroke_color=MARKER_COLOR, stroke_width=2,
            fill_color=MARKER_COLOR, fill_opacity=0.3,
        )
        gen_marker.set_height(0.3)
        gen_marker.move_to(axis.get_center() + RIGHT * gen_x_init + UP * 0.35)

        # Gap region between markers
        gap_rect = Rectangle(
            width=gen_x_init - mem_x,
            height=2.2,
            stroke_width=0,
            fill_color=GAP_AMBER,
            fill_opacity=0.18,
        )
        gap_rect.move_to(
            axis.get_center()
            + RIGHT * (mem_x + gen_x_init) / 2
            + UP * 0.9
        )

        gap_label = Text("delay", font_size=18, color=GAP_AMBER)
        gap_label.set_backstroke(BLACK, 3)
        gap_label.move_to(gap_rect)

        timeline = VGroup(
            axis, axis_label, train_curve, val_curve,
            mem_marker, gen_marker, gap_rect, gap_label,
        )

        # ── Beat 1: Hold recap timeline in place (~1.2 s) ──────
        self.play(FadeIn(timeline, shift=UP * 0.2), run_time=1.0)
        self.wait(0.2)
        # cumulative ≈ 1.2 s

        # ── Beat 2: Stretch the gap — gen_marker slides right (~1.0 s) ──
        gen_x_far = 3.8
        new_width = gen_x_far - mem_x
        new_center_x = (mem_x + gen_x_far) / 2

        self.play(
            gen_marker.animate.move_to(
                axis.get_center() + RIGHT * gen_x_far + UP * 0.35
            ),
            gap_rect.animate.stretch_to_fit_width(new_width).move_to(
                axis.get_center() + RIGHT * new_center_x + UP * 0.9
            ),
            gap_label.animate.move_to(
                axis.get_center() + RIGHT * new_center_x + UP * 0.9
            ),
            run_time=1.0,
        )
        # cumulative ≈ 2.2 s

        # ── Beat 3: Oscillate gap width (2 cycles, sinusoidal) (~2.0 s) ──
        # Use updaters for smooth oscillation
        osc_state = {"t": 0.0}
        axis_cy = axis.get_center()[1]

        def oscillate_gap(dt):
            osc_state["t"] += dt
            t = osc_state["t"]
            # Sinusoidal between mem_x+0.8 and gen_x_far over 2 cycles in 2.0 s
            freq = 2.0  # cycles per 2 seconds → 1 Hz
            phase = np.sin(2 * np.pi * freq * t)
            gen_x = mem_x + 1.0 + (gen_x_far - mem_x - 1.0) * (0.5 + 0.5 * phase)
            w = gen_x - mem_x
            cx = (mem_x + gen_x) / 2

            gen_marker.move_to(
                np.array([axis.get_center()[0] + gen_x, axis_cy + 0.35, 0])
            )
            gap_rect.stretch_to_fit_width(max(w, 0.1))
            gap_rect.move_to(
                np.array([axis.get_center()[0] + cx, axis_cy + 0.9, 0])
            )
            gap_label.move_to(gap_rect.get_center())

            # Color shift: amber at wide, teal at narrow
            alpha = 0.5 + 0.5 * phase  # 0 = narrow/teal, 1 = wide/amber
            col = interpolate_color(
                color_to_rgb(GAP_TEAL),
                color_to_rgb(GAP_AMBER),
                alpha,
            )
            gap_rect.set_fill(rgb_to_hex(col), opacity=0.22)
            gap_label.set_color(rgb_to_hex(col))

        self.add_updater(oscillate_gap)
        self.wait(2.0)
        self.remove_updater(oscillate_gap)
        # cumulative ≈ 4.2 s

        # ── Beat 4: Factor slots + rightward handoff (~1.6 s) ──
        # Fade gap to neutral, show empty factor slots below
        slot_texts = ["?", "?", "?"]
        slots = VGroup()
        for i, txt in enumerate(slot_texts):
            box = RoundedRectangle(
                width=1.0, height=0.6,
                corner_radius=0.08,
                stroke_color=SLOT_COLOR, stroke_width=1.5,
                fill_color=SLOT_COLOR, fill_opacity=0.06,
            )
            label = Text(txt, font_size=22, color=SLOT_COLOR)
            label.set_backstroke(BLACK, 3)
            label.move_to(box)
            slot = VGroup(box, label)
            slots.add(slot)
        slots.arrange(RIGHT, buff=0.4)
        slots.next_to(axis, DOWN, buff=0.7)

        what_controls = Text(
            "what controls the delay?", font_size=20, color=GREY_A
        )
        what_controls.set_backstroke(BLACK, 3)
        what_controls.next_to(slots, DOWN, buff=0.25)

        # Forward arrow
        fwd_arrow = Arrow(
            RIGHT * 3.5 + DOWN * 0.3,
            RIGHT * 5.2 + DOWN * 0.3,
            stroke_color=ARROW_COLOR, stroke_width=4,
            buff=0,
        )
        ch4_label = Text("ch 4", font_size=20, color=ARROW_COLOR)
        ch4_label.set_backstroke(BLACK, 3)
        ch4_label.next_to(fwd_arrow, UP, buff=0.1)

        self.play(
            FadeIn(slots, shift=UP * 0.2),
            FadeIn(what_controls, shift=UP * 0.1),
            GrowArrow(fwd_arrow),
            FadeIn(ch4_label, shift=DOWN * 0.1),
            run_time=1.2,
        )
        # cumulative ≈ 5.4 s

        # ── Hold ──
        self.wait(0.403)
        # cumulative ≈ 5.803 s
