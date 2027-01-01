from manimlib import *
import numpy as np

# ── Brand colors ──────────────────────────────────────────────
BG_DEEP = "#0D0B10"
AMBER = "#D4A039"
AMBER_LIGHT = "#F0C95C"
AMBER_DARK = "#A07828"
LAVENDER = "#8B7EC8"
LAVENDER_LIGHT = "#AEA3DC"
POSITIVE = "#6BAF6E"
NEGATIVE = "#C75D4A"
TEXT_PRIMARY = "#F0E6D8"
TEXT_SECONDARY = "#9A8F82"
TEXT_MUTED = "#5A5260"
STROKE_DIM = "#3A3240"
BG_SURFACE = "#1A1620"


def _train_acc(x):
    """Training accuracy: rises fast to ~1.0 (memorization)."""
    return 1.0 - 0.95 * np.exp(-0.0008 * x)


def _val_acc(x):
    """Validation accuracy: flat plateau then delayed rise (grokking)."""
    base = 0.15
    grok_rise = 0.80 / (1.0 + np.exp(-0.0025 * (x - 5000)))
    return base + grok_rise


class Seg440_c7_s1(Scene):
    """
    Practitioner Training Dashboard: morph inherited two-milestone
    timeline into a dual-curve dashboard with log-scale x-axis.
    Visual: synthesis-board
    Duration: 19.221 s
    """

    # ── Timing budget (total ≈ 19.221 s) ──
    T_TIMELINE_IN = 1.2        # recreate inherited timeline
    T_MORPH_AXES = 2.5         # morph timeline → dashboard axes
    T_LOG_TRANSFORM = 2.0      # linear → log tick transform
    T_LOG_LABEL = 0.8          # "Training Steps (log)" label
    T_DRAW_CURVES = 3.5        # draw both curves simultaneously
    T_FLAT_HIGHLIGHT = 2.0     # highlight the flat-plateau misconception zone
    T_CORRECTION = 2.5         # visual correction: "delayed transition, not dead end"
    T_DASHBOARD_SETTLE = 2.0   # dashboard title + legend settle
    T_MONITOR_LABEL = 1.5      # "Monitor both curves" label
    T_HOLD = 1.221             # final hold

    def setup(self):
        self.camera.background_rgba = [
            int(BG_DEEP[1:3], 16) / 255,
            int(BG_DEEP[3:5], 16) / 255,
            int(BG_DEEP[5:7], 16) / 255,
            1.0,
        ]

    def construct(self):
        # ── Beat 0: Inherited two-milestone timeline from c7-header ──
        timeline = Line(LEFT * 5, RIGHT * 5, stroke_color=STROKE_DIM, stroke_width=2)
        timeline.shift(DOWN * 0.5)

        mem_dot = Dot(LEFT * 2 + DOWN * 0.5, radius=0.12, color=AMBER)
        mem_label = Text("Memorization", font_size=16, color=AMBER)
        mem_label.set_backstroke(BG_DEEP, 3)
        mem_label.next_to(mem_dot, UP, buff=0.2)

        gen_dot = Dot(RIGHT * 2.5 + DOWN * 0.5, radius=0.12, color=LAVENDER)
        gen_label = Text("Generalization", font_size=16, color=LAVENDER)
        gen_label.set_backstroke(BG_DEEP, 3)
        gen_label.next_to(gen_dot, UP, buff=0.2)

        gap_arrow = Arrow(
            mem_dot.get_center() + RIGHT * 0.2,
            gen_dot.get_center() + LEFT * 0.2,
            buff=0.15, stroke_color=TEXT_MUTED, stroke_width=2,
        )
        gap_label = Text("compute gap", font_size=13, color=TEXT_MUTED)
        gap_label.next_to(gap_arrow, DOWN, buff=0.1)

        timeline_group = VGroup(
            timeline, mem_dot, mem_label, gen_dot, gen_label, gap_arrow, gap_label,
        )

        self.play(FadeIn(timeline_group, shift=UP * 0.15), run_time=self.T_TIMELINE_IN)
        # cumulative: 1.2

        # ── Beat 1: Morph timeline into dashboard axes ──
        axes = Axes(
            x_range=[0, 10000, 2000],
            y_range=[0, 1.05, 0.25],
            width=9, height=4.5,
            axis_config={
                "include_tip": False,
                "stroke_color": TEXT_SECONDARY,
                "stroke_width": 1.2,
            },
        )
        axes.shift(DOWN * 0.3)

        # Linear tick labels (will be replaced by log)
        linear_ticks = VGroup()
        for val in [0, 2000, 4000, 6000, 8000, 10000]:
            tick_label = Text(str(val), font_size=12, color=TEXT_MUTED)
            tick_label.next_to(axes.c2p(val, 0), DOWN, buff=0.15)
            linear_ticks.add(tick_label)

        y_label = Text("Accuracy", font_size=14, color=TEXT_MUTED)
        y_label.rotate(90 * DEGREES)
        y_label.next_to(axes.y_axis, LEFT, buff=0.35)

        self.play(
            FadeOut(mem_label), FadeOut(gen_label),
            FadeOut(gap_arrow), FadeOut(gap_label),
            ReplacementTransform(timeline, axes.x_axis),
            FadeIn(axes.y_axis, shift=LEFT * 0.1),
            FadeTransform(mem_dot, Dot(axes.c2p(1500, 0.5), radius=0.08, color=AMBER)),
            FadeTransform(gen_dot, Dot(axes.c2p(6000, 0.5), radius=0.08, color=LAVENDER)),
            LaggedStartMap(FadeIn, linear_ticks, lag_ratio=0.1),
            FadeIn(y_label),
            run_time=self.T_MORPH_AXES,
        )
        # Remove transient milestone dots
        self.remove(*[m for m in self.mobjects if isinstance(m, Dot) and m.get_radius() < 0.1])
        # cumulative: 3.7

        # ── Beat 2: Linear → Log tick transform ──
        log_ticks = VGroup()
        log_values = [10, 100, 1000, 5000, 10000]
        for val in log_values:
            # Map log-scale position onto the linear axis range
            log_pos = np.log10(max(val, 1)) / np.log10(10000) * 10000
            tick_label = Text(f"{val:,}", font_size=12, color=TEXT_MUTED)
            tick_label.next_to(axes.c2p(log_pos, 0), DOWN, buff=0.15)
            log_ticks.add(tick_label)

        x_axis_label = Text("Training Steps (log)", font_size=16, color=AMBER_LIGHT)
        x_axis_label.set_backstroke(BG_DEEP, 3)
        x_axis_label.next_to(axes.x_axis, DOWN, buff=0.45)

        self.play(
            FadeTransform(linear_ticks, log_ticks),
            run_time=self.T_LOG_TRANSFORM,
        )
        # cumulative: 5.7

        self.play(
            FadeIn(x_axis_label, shift=UP * 0.1),
            run_time=self.T_LOG_LABEL,
        )
        # cumulative: 6.5

        # ── Beat 3: Draw both curves simultaneously ──
        # Map x to log-scale for display: real step → log position on axes
        def step_to_axis(step):
            return np.log10(max(step, 1)) / np.log10(10000) * 10000

        train_curve = axes.get_graph(
            lambda x: _train_acc(x / (10000 / 10000)),  # identity mapping
            x_range=[1, 10000, 50],
            color=AMBER,
            stroke_width=3,
        )
        # Remap the train curve to log-scale x positions
        train_pts = []
        for step in np.linspace(10, 10000, 300):
            ax_x = step_to_axis(step)
            ax_y = _train_acc(step)
            train_pts.append(axes.c2p(ax_x, ax_y))
        train_curve = VMobject(stroke_color=AMBER, stroke_width=3)
        train_curve.set_points_smoothly([np.array(p) for p in train_pts])

        val_pts = []
        for step in np.linspace(10, 10000, 300):
            ax_x = step_to_axis(step)
            ax_y = _val_acc(step)
            val_pts.append(axes.c2p(ax_x, ax_y))
        val_curve = VMobject(stroke_color=LAVENDER, stroke_width=3)
        val_curve.set_points_smoothly([np.array(p) for p in val_pts])

        train_legend = Text("Train acc", font_size=14, color=AMBER)
        train_legend.set_backstroke(BG_DEEP, 3)
        val_legend = Text("Val acc", font_size=14, color=LAVENDER)
        val_legend.set_backstroke(BG_DEEP, 3)
        train_legend.move_to(axes.c2p(9500, 1.02) + UP * 0.25)
        val_legend.move_to(axes.c2p(9500, 0.92) + UP * 0.25)

        self.play(
            ShowCreation(train_curve),
            ShowCreation(val_curve),
            FadeIn(train_legend, time_span=(1.5, 2.5)),
            FadeIn(val_legend, time_span=(1.5, 2.5)),
            run_time=self.T_DRAW_CURVES,
        )
        # cumulative: 10.0

        # ── Beat 4: Highlight the flat-plateau misconception ──
        # Zone where val is flat but train is near-perfect
        plateau_x_start = step_to_axis(500)
        plateau_x_end = step_to_axis(3500)
        plateau_rect = Rectangle(
            width=axes.c2p(plateau_x_end, 0)[0] - axes.c2p(plateau_x_start, 0)[0],
            height=axes.get_height() * 0.85,
            fill_color=NEGATIVE,
            fill_opacity=0.08,
            stroke_color=NEGATIVE,
            stroke_width=1,
            stroke_opacity=0.4,
        )
        plateau_rect.move_to(
            (np.array(axes.c2p(plateau_x_start, 0.5)) + np.array(axes.c2p(plateau_x_end, 0.5))) / 2
        )

        misconception_label = Text(
            "\"Dead end?\"", font_size=20, color=NEGATIVE,
        )
        misconception_label.set_backstroke(BG_DEEP, 3)
        misconception_label.next_to(plateau_rect, UP, buff=0.15)

        self.play(
            FadeIn(plateau_rect),
            FadeIn(misconception_label, shift=DOWN * 0.1),
            run_time=self.T_FLAT_HIGHLIGHT,
        )
        # cumulative: 12.0

        # ── Beat 5: Visual correction — delayed transition, not dead end ──
        correction_label = Text(
            "Delayed transition", font_size=20, color=POSITIVE,
        )
        correction_label.set_backstroke(BG_DEEP, 3)
        correction_label.move_to(misconception_label.get_center())

        # Highlight the grokking transition zone
        grok_x_start = step_to_axis(3500)
        grok_x_end = step_to_axis(7000)
        grok_arrow = Arrow(
            axes.c2p(grok_x_start, 0.35),
            axes.c2p(grok_x_end, 0.85),
            buff=0.05,
            stroke_color=POSITIVE,
            stroke_width=3,
        )

        self.play(
            FadeTransform(misconception_label, correction_label),
            plateau_rect.animate.set_fill(POSITIVE, opacity=0.06).set_stroke(POSITIVE, width=1, opacity=0.3),
            GrowArrow(grok_arrow),
            run_time=self.T_CORRECTION,
        )
        # cumulative: 14.5

        # ── Beat 6: Dashboard title + legend settle ──
        # Fade out correction annotations
        dash_title = Text("PRACTITIONER VIEW", font_size=22, color=TEXT_SECONDARY)
        dash_title.set_backstroke(BG_DEEP, 3)
        dash_title.next_to(axes, UP, buff=0.25)

        self.play(
            FadeOut(correction_label),
            FadeOut(plateau_rect),
            FadeOut(grok_arrow),
            FadeIn(dash_title, shift=DOWN * 0.1),
            run_time=self.T_DASHBOARD_SETTLE,
        )
        # cumulative: 16.5

        # ── Beat 7: "Monitor both curves" crystallization ──
        monitor_label = Text(
            "Monitor both curves on a shared log-scale timeline",
            font_size=18, color=AMBER_LIGHT,
        )
        monitor_label.set_backstroke(BG_DEEP, 3)
        monitor_label.next_to(axes, DOWN, buff=0.65)

        # Pulse both curves briefly
        self.play(
            FadeIn(monitor_label, shift=UP * 0.1),
            train_curve.animate.set_stroke(width=5),
            val_curve.animate.set_stroke(width=5),
            run_time=self.T_MONITOR_LABEL * 0.6,
        )
        self.play(
            train_curve.animate.set_stroke(width=3),
            val_curve.animate.set_stroke(width=3),
            run_time=self.T_MONITOR_LABEL * 0.4,
        )
        # cumulative: 18.0

        # ── Hold — stable composite dashboard state ──
        self.wait(self.T_HOLD)
        # cumulative: 19.221
