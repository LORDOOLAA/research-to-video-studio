from manimlib import *
import numpy as np


# ── Brand colors ──────────────────────────────────────────────
BG_DEEP = "#0D0B10"
AMBER = "#D4A039"
AMBER_LIGHT = "#F0C95C"
LAVENDER = "#8B7EC8"
LAVENDER_LIGHT = "#AEA3DC"
POSITIVE = "#6BAF6E"
NEGATIVE = "#C75D4A"
TEXT_PRIMARY = "#F0E6D8"
TEXT_SECONDARY = "#9A8F82"
TEXT_MUTED = "#5A5260"
STROKE_DIM = "#3A3240"
SLIDER_TRACK = "#2A2430"
SLIDER_ACTIVE = "#D4A039"
SLIDER_LOCKED = "#3A3240"
KNOB_ACTIVE = "#F0C95C"
KNOB_LOCKED = "#5A5260"


def _base_val_loss(x, data_frac=0.5, reg=0.01, noise=0.0):
    """Parameterized validation loss: delayed grokking curve."""
    delay = 6000 * (1.0 - data_frac) + 3000 * np.exp(-30 * reg) + 2000 * noise
    sharpness = 0.004 + 0.003 * data_frac + 0.002 * reg
    base = 2.0 * np.exp(-0.0005 * x)
    grok_drop = 1.2 / (1.0 + np.exp(-sharpness * (x - delay)))
    noise_jitter = noise * 0.15 * np.sin(0.02 * x)
    return np.clip(base - grok_drop + 0.15 + noise_jitter, 0.05, 2.5)


def _train_loss(x):
    return 2.2 * np.exp(-0.004 * x) + 0.05


class Seg450_c7_s2(Scene):
    """
    Research Control Surface: transform practitioner dashboard into
    a multi-axis researcher control surface with three independent knobs.
    Visual: synthesis-board
    Duration: 23.488 s
    """

    # ── Timing budget (total = 23.488 s) ──
    # Each sweep block includes 0.3s activation flash
    T_SHRINK = 1.6        # shrink dashboard to inset
    T_LAB_FRAME = 1.0     # lab frame border + title
    T_SLIDERS_IN = 1.5    # three slider outlines appear
    T_ACTIVATE = 0.3      # slider activation flash (×3 = 0.9)
    T_SWEEP1 = 4.2        # data fraction sweep
    T_RESET1 = 0.6        # reset curve
    T_SWEEP2 = 4.2        # regularization sweep
    T_RESET2 = 0.6        # reset curve
    T_SWEEP3 = 3.7        # noise sweep
    T_CONVERGE = 2.5      # all three sliders activate, curve stabilizes
    T_HOLD = 2.688        # final hold
    # Sum: 1.6+1.0+1.5 + 3×0.3 + 4.2+0.6+4.2+0.6+3.7 + 2.5+2.688 = 23.488 ✓

    def setup(self):
        self.camera.background_rgba = [
            int(BG_DEEP[1:3], 16) / 255,
            int(BG_DEEP[3:5], 16) / 255,
            int(BG_DEEP[5:7], 16) / 255,
            1.0,
        ]

    def construct(self):
        # ── Beat 0: Continuity anchor — practitioner dashboard from c7-s1 ──
        dash_axes = Axes(
            x_range=[0, 10000, 2000],
            y_range=[0, 2.5, 0.5],
            width=8, height=4,
            axis_config={
                "include_tip": False,
                "stroke_color": TEXT_SECONDARY,
                "stroke_width": 1,
            },
        )
        train_curve = dash_axes.get_graph(_train_loss, color=AMBER, stroke_width=2)
        val_curve = dash_axes.get_graph(
            lambda x: _base_val_loss(x, 0.5, 0.01, 0.0),
            color=LAVENDER, stroke_width=2,
        )
        dash_title = Text("PRACTITIONER VIEW", font_size=18, color=TEXT_SECONDARY)
        dash_title.next_to(dash_axes, UP, buff=0.15)
        dashboard = VGroup(dash_axes, train_curve, val_curve, dash_title)
        dashboard.center()

        self.add(dashboard)

        # Shrink dashboard to top-right corner as persistent inset
        inset_target = RIGHT * 4.8 + UP * 3.0
        self.play(
            dashboard.animate.scale(0.22).move_to(inset_target).set_opacity(0.5),
            run_time=self.T_SHRINK,
        )
        # cumulative: 1.6

        # ── Beat 1: Lab frame + title ──
        lab_border = RoundedRectangle(
            width=11.0, height=6.5, corner_radius=0.2,
            stroke_color=LAVENDER, stroke_width=1.5,
            fill_color=BG_DEEP, fill_opacity=0.0,
        ).move_to(DOWN * 0.2)

        lab_title = Text("RESEARCH CONTROL SURFACE", font_size=24, color=LAVENDER_LIGHT)
        lab_title.set_backstroke(BG_DEEP, 3)
        lab_title.next_to(lab_border, UP, buff=0.08)

        self.play(
            ShowCreation(lab_border),
            FadeIn(lab_title, shift=DOWN * 0.1),
            run_time=self.T_LAB_FRAME,
        )
        # cumulative: 2.6

        # ── Central loss-curve display axes ──
        center_axes = Axes(
            x_range=[0, 10000, 2500],
            y_range=[0, 2.5, 0.5],
            width=5.5, height=3.2,
            axis_config={
                "include_tip": False,
                "stroke_color": TEXT_SECONDARY,
                "stroke_width": 1.2,
            },
        )
        center_axes.move_to(RIGHT * 1.2 + DOWN * 0.3)
        x_lbl = Text("steps", font_size=14, color=TEXT_MUTED)
        x_lbl.next_to(center_axes.x_axis, DOWN, buff=0.12)
        y_lbl = Text("val loss", font_size=14, color=TEXT_MUTED)
        y_lbl.next_to(center_axes.y_axis, LEFT, buff=0.12)

        # ── Three slider controls (left side) ──
        slider_x = LEFT * 4.2
        slider_labels = ["Data Fraction", "Regularization λ", "Noise σ"]
        slider_y_positions = [UP * 1.2, DOWN * 0.3, DOWN * 1.8]
        slider_colors = [POSITIVE, AMBER, NEGATIVE]
        track_w = 2.2

        sliders = []
        knobs = []
        slider_groups = []
        value_labels = []

        for i in range(3):
            lbl = Text(slider_labels[i], font_size=16, color=TEXT_PRIMARY)
            lbl.move_to(slider_x + slider_y_positions[i] + UP * 0.35)

            track = Line(
                slider_x + LEFT * (track_w / 2) + slider_y_positions[i],
                slider_x + RIGHT * (track_w / 2) + slider_y_positions[i],
                stroke_color=SLIDER_LOCKED, stroke_width=5,
            )

            knob = Dot(
                slider_x + LEFT * (track_w / 4) + slider_y_positions[i],
                radius=0.1,
                color=KNOB_LOCKED,
            )

            val_txt = Text("—", font_size=13, color=TEXT_MUTED)
            val_txt.next_to(track, DOWN, buff=0.08)

            grp = VGroup(lbl, track, knob, val_txt)
            sliders.append(track)
            knobs.append(knob)
            slider_groups.append(grp)
            value_labels.append(val_txt)

        self.play(
            FadeIn(center_axes, shift=UP * 0.2),
            FadeIn(x_lbl), FadeIn(y_lbl),
            LaggedStart(
                *[FadeIn(sg, shift=RIGHT * 0.3) for sg in slider_groups],
                lag_ratio=0.2,
            ),
            run_time=self.T_SLIDERS_IN,
        )
        # cumulative: 4.1

        # ── Beat 2: Sweep Data Fraction (others locked) ──
        self.play(
            sliders[0].animate.set_stroke(POSITIVE, width=5),
            knobs[0].animate.set_color(POSITIVE),
            run_time=self.T_ACTIVATE,
        )
        # cumulative: 4.4

        df_tracker = ValueTracker(0.3)

        live_curve = always_redraw(
            lambda: center_axes.get_graph(
                lambda x: _base_val_loss(x, df_tracker.get_value(), 0.01, 0.0),
                color=LAVENDER, stroke_width=3,
            )
        )

        knobs[0].add_updater(
            lambda m: m.move_to(
                sliders[0].get_start()
                + (sliders[0].get_end() - sliders[0].get_start())
                * (df_tracker.get_value() - 0.0) / 1.0
            )
        )
        value_labels[0].add_updater(
            lambda m: m.become(
                Text(f"{df_tracker.get_value():.1f}", font_size=13, color=POSITIVE)
            ).next_to(sliders[0], DOWN, buff=0.08)
        )

        delay_marker = always_redraw(
            lambda: self._make_delay_marker(
                center_axes, df_tracker.get_value(), 0.01, 0.0, POSITIVE
            )
        )

        self.add(live_curve, delay_marker)

        # Sweep: 0.3 → 0.7 → 1.0
        self.play(
            df_tracker.animate.set_value(0.7),
            run_time=self.T_SWEEP1 * 0.5,
            rate_func=smooth,
        )
        self.play(
            df_tracker.animate.set_value(1.0),
            run_time=self.T_SWEEP1 * 0.5,
            rate_func=smooth,
        )
        # cumulative: 8.6

        # ── Reset for next sweep ──
        knobs[0].clear_updaters()
        value_labels[0].clear_updaters()
        self.remove(delay_marker)

        self.play(
            df_tracker.animate.set_value(0.5),
            sliders[0].animate.set_stroke(SLIDER_LOCKED, width=5),
            knobs[0].animate.set_color(KNOB_LOCKED),
            run_time=self.T_RESET1,
        )
        # cumulative: 9.2

        # ── Beat 3: Sweep Regularization (others locked) ──
        self.play(
            sliders[1].animate.set_stroke(AMBER, width=5),
            knobs[1].animate.set_color(AMBER),
            run_time=self.T_ACTIVATE,
        )
        # cumulative: 9.5

        reg_tracker = ValueTracker(0.0)

        self.remove(live_curve)
        live_curve2 = always_redraw(
            lambda: center_axes.get_graph(
                lambda x: _base_val_loss(x, 0.5, reg_tracker.get_value(), 0.0),
                color=LAVENDER, stroke_width=3,
            )
        )

        knobs[1].add_updater(
            lambda m: m.move_to(
                sliders[1].get_start()
                + (sliders[1].get_end() - sliders[1].get_start())
                * min(reg_tracker.get_value() / 0.1, 1.0)
            )
        )
        value_labels[1].add_updater(
            lambda m: m.become(
                Text(f"{reg_tracker.get_value():.3f}", font_size=13, color=AMBER)
            ).next_to(sliders[1], DOWN, buff=0.08)
        )

        delay_marker2 = always_redraw(
            lambda: self._make_delay_marker(
                center_axes, 0.5, reg_tracker.get_value(), 0.0, AMBER
            )
        )

        self.add(live_curve2, delay_marker2)

        # Sweep: 0 → 0.01 → 0.1
        self.play(
            reg_tracker.animate.set_value(0.01),
            run_time=self.T_SWEEP2 * 0.45,
            rate_func=smooth,
        )
        self.play(
            reg_tracker.animate.set_value(0.1),
            run_time=self.T_SWEEP2 * 0.55,
            rate_func=smooth,
        )
        # cumulative: 13.7

        # ── Reset for noise sweep ──
        knobs[1].clear_updaters()
        value_labels[1].clear_updaters()
        self.remove(delay_marker2)

        self.play(
            reg_tracker.animate.set_value(0.01),
            sliders[1].animate.set_stroke(SLIDER_LOCKED, width=5),
            knobs[1].animate.set_color(KNOB_LOCKED),
            run_time=self.T_RESET2,
        )
        # cumulative: 14.3

        # ── Beat 4: Sweep Noise (others locked) ──
        self.play(
            sliders[2].animate.set_stroke(NEGATIVE, width=5),
            knobs[2].animate.set_color(NEGATIVE),
            run_time=self.T_ACTIVATE,
        )
        # cumulative: 14.6

        noise_tracker = ValueTracker(0.0)

        self.remove(live_curve2)
        live_curve3 = always_redraw(
            lambda: center_axes.get_graph(
                lambda x: _base_val_loss(x, 0.5, 0.01, noise_tracker.get_value()),
                color=LAVENDER, stroke_width=3,
            )
        )

        knobs[2].add_updater(
            lambda m: m.move_to(
                sliders[2].get_start()
                + (sliders[2].get_end() - sliders[2].get_start())
                * min(noise_tracker.get_value() / 1.0, 1.0)
            )
        )
        value_labels[2].add_updater(
            lambda m: m.become(
                Text(f"{noise_tracker.get_value():.2f}", font_size=13, color=NEGATIVE)
            ).next_to(sliders[2], DOWN, buff=0.08)
        )

        delay_marker3 = always_redraw(
            lambda: self._make_delay_marker(
                center_axes, 0.5, 0.01, noise_tracker.get_value(), NEGATIVE
            )
        )

        self.add(live_curve3, delay_marker3)

        # Sweep: 0 → 0.5 → 1.0
        self.play(
            noise_tracker.animate.set_value(0.5),
            run_time=self.T_SWEEP3 * 0.5,
            rate_func=smooth,
        )
        self.play(
            noise_tracker.animate.set_value(1.0),
            run_time=self.T_SWEEP3 * 0.5,
            rate_func=smooth,
        )
        # cumulative: 18.3

        knobs[2].clear_updaters()
        value_labels[2].clear_updaters()
        self.remove(delay_marker3)

        # ── Beat 5: All three activate — "independent knobs" moment ──
        self.remove(live_curve3)

        final_df = ValueTracker(0.7)
        final_reg = ValueTracker(0.05)
        final_noise = ValueTracker(0.2)

        live_curve_final = always_redraw(
            lambda: center_axes.get_graph(
                lambda x: _base_val_loss(
                    x, final_df.get_value(),
                    final_reg.get_value(),
                    final_noise.get_value(),
                ),
                color=LAVENDER, stroke_width=3,
            )
        )
        self.add(live_curve_final)

        knob_label = Text(
            "3 independent knobs on grokking delay",
            font_size=18, color=AMBER_LIGHT,
        )
        knob_label.set_backstroke(BG_DEEP, 3)
        knob_label.next_to(center_axes, DOWN, buff=0.45)

        self.play(
            sliders[0].animate.set_stroke(POSITIVE, width=5),
            sliders[1].animate.set_stroke(AMBER, width=5),
            sliders[2].animate.set_stroke(NEGATIVE, width=5),
            knobs[0].animate.set_color(POSITIVE),
            knobs[1].animate.set_color(AMBER),
            knobs[2].animate.set_color(NEGATIVE),
            FadeIn(knob_label, shift=UP * 0.1),
            run_time=self.T_CONVERGE,
        )
        # cumulative: 20.8

        # ── Hold — the assembled control surface ──
        self.wait(self.T_HOLD)
        # cumulative: 23.488

    @staticmethod
    def _make_delay_marker(axes, df, reg, noise, color):
        """Small vertical dashed line at the estimated grokking delay point."""
        delay = 6000 * (1.0 - df) + 3000 * np.exp(-30 * reg) + 2000 * noise
        delay = np.clip(delay, 100, 9800)
        top = axes.c2p(delay, 2.3)
        bot = axes.c2p(delay, 0)
        line = DashedLine(
            top, bot,
            dash_length=0.08,
            stroke_color=color, stroke_width=1.5, stroke_opacity=0.6,
        )
        lbl = Text("delay", font_size=12, color=color)
        lbl.set_backstroke("#0D0B10", 3)
        lbl.next_to(line, UP, buff=0.06)
        return VGroup(line, lbl)
