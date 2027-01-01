from manimlib import *
import numpy as np

# ── PP Brand Palette ─────────────────────────────────────────
BG_DEEP       = "#0D0B10"
BG_SURFACE    = "#1A1620"
BG_ELEVATED   = "#241F2C"
AMBER         = "#D4A039"
AMBER_LIGHT   = "#F0C95C"
AMBER_DARK    = "#A07828"
LAVENDER      = "#8B7EC8"
LAVENDER_LIGHT = "#AEA3DC"
POSITIVE      = "#6BAF6E"
NEGATIVE      = "#C75D4A"
TEXT_PRIMARY   = "#F0E6D8"
TEXT_SECONDARY = "#9A8F82"
TEXT_MUTED     = "#5A5260"
STROKE_DIM     = "#3A3240"


class Seg370_c6_s1(Scene):
    """
    problem-contrast: Side-by-side twin-network comparison.
    Identical training accuracy conceals divergent internal strategies.
    Pivots the explanatory frame from capacity to optimization.
    Target duration: 22.741 s
    """

    def construct(self):
        self.camera.background_rgba = [
            int(BG_DEEP[1:3], 16) / 255,
            int(BG_DEEP[3:5], 16) / 255,
            int(BG_DEEP[5:7], 16) / 255,
            1.0,
        ]

        # ══════════════════════════════════════════════════════════
        # BEAT 1  Corrupt-label scatter + twin network silhouettes
        #         (0 → ~5.5 s)
        # ══════════════════════════════════════════════════════════

        # Scatter plot (inherited from c6-header conceptually)
        rng = np.random.RandomState(7)
        n_pts = 30
        xs = rng.uniform(-2.5, 2.5, n_pts)
        ys = rng.uniform(-2.0, 2.0, n_pts)
        # ~40% corrupted labels
        true_labels = (ys > 0.4 * xs).astype(float)
        corrupted = rng.random(n_pts) < 0.4
        labels = np.where(corrupted, 1 - true_labels, true_labels)

        scatter_group = VGroup()
        for x, y, lab, corr in zip(xs, ys, labels, corrupted):
            color = AMBER_LIGHT if lab > 0.5 else LAVENDER
            dot = Dot(
                point=np.array([x * 0.9, y * 0.9, 0]),
                radius=0.06,
                color=color,
            )
            if corr:
                dot.set_stroke(NEGATIVE, 1.5)
            scatter_group.add(dot)
        scatter_group.move_to(ORIGIN)

        scatter_title = Text(
            "Corrupted labels", font_size=22, color=TEXT_SECONDARY,
        )
        scatter_title.set_backstroke(BG_DEEP, 4)
        scatter_title.next_to(scatter_group, UP, buff=0.25)

        # Fade in scatter
        self.play(
            LaggedStartMap(FadeIn, scatter_group, lag_ratio=0.04),
            FadeIn(scatter_title, shift=DOWN * 0.08),
            run_time=1.8,
        )
        # cumul ≈ 1.8 s

        # Slide scatter left and create twin network silhouettes
        left_center = LEFT * 4.2
        right_center = RIGHT * 1.8

        # Build a simple network silhouette (stack of layers)
        def make_network_silhouette(center, label_text, accent_color):
            layers_group = VGroup()
            widths = [0.6, 1.2, 1.6, 1.2, 0.6]
            for i, w in enumerate(widths):
                rect = RoundedRectangle(
                    width=w, height=0.35, corner_radius=0.08,
                )
                rect.set_fill(BG_SURFACE, 0.9)
                rect.set_stroke(accent_color, 1.5)
                rect.shift(DOWN * i * 0.55)
                layers_group.add(rect)
            layers_group.move_to(center)
            label = Text(label_text, font_size=20, color=TEXT_PRIMARY)
            label.set_backstroke(BG_DEEP, 4)
            label.next_to(layers_group, UP, buff=0.2)
            return VGroup(layers_group, label)

        net_left = make_network_silhouette(
            LEFT * 2.2 + DOWN * 0.3, "Network A", AMBER,
        )
        net_right = make_network_silhouette(
            RIGHT * 2.2 + DOWN * 0.3, "Network B", LAVENDER,
        )

        self.play(
            scatter_group.animate.scale(0.5).move_to(UP * 3.0),
            FadeTransform(scatter_title, Text(
                "Same corrupted data", font_size=18, color=TEXT_MUTED,
            ).set_backstroke(BG_DEEP, 3).move_to(UP * 3.55)),
            FadeIn(net_left, shift=RIGHT * 0.3),
            FadeIn(net_right, shift=LEFT * 0.3),
            run_time=2.2,
        )
        # cumul ≈ 4.0 s

        # Arrows from scatter to both networks
        arrow_left = Arrow(
            scatter_group.get_bottom() + LEFT * 0.3,
            net_left[1].get_top(),
            buff=0.1, stroke_width=2, tip_length=0.1,
            color=STROKE_DIM,
        )
        arrow_right = Arrow(
            scatter_group.get_bottom() + RIGHT * 0.3,
            net_right[1].get_top(),
            buff=0.1, stroke_width=2, tip_length=0.1,
            color=STROKE_DIM,
        )
        self.play(
            GrowArrow(arrow_left), GrowArrow(arrow_right),
            run_time=0.8,
        )
        self.wait(0.5)
        # cumul ≈ 5.3 s

        # ══════════════════════════════════════════════════════════
        # BEAT 2  Both bars grow to 100% training accuracy
        #         (5.3 → ~11.0 s)
        # ══════════════════════════════════════════════════════════

        # Bar gauges for training accuracy
        bar_width = 1.4
        bar_height = 0.28

        def make_bar_gauge(center, accent_color):
            bg = RoundedRectangle(
                width=bar_width, height=bar_height, corner_radius=0.06,
            )
            bg.set_fill(BG_ELEVATED, 0.9)
            bg.set_stroke(STROKE_DIM, 1)
            bg.move_to(center)

            fill_rect = Rectangle(
                width=0.01, height=bar_height - 0.06,
            )
            fill_rect.set_fill(accent_color, 0.85)
            fill_rect.set_stroke(width=0)
            fill_rect.align_to(bg, LEFT).shift(RIGHT * 0.04)

            return bg, fill_rect

        bar_y = DOWN * 2.3
        bg_l, fill_l = make_bar_gauge(LEFT * 2.2 + bar_y, AMBER)
        bg_r, fill_r = make_bar_gauge(RIGHT * 2.2 + bar_y, LAVENDER)

        train_label = Text(
            "Train accuracy", font_size=18, color=TEXT_SECONDARY,
        )
        train_label.set_backstroke(BG_DEEP, 3)
        train_label.next_to(VGroup(bg_l, bg_r), UP, buff=0.15)

        self.play(
            FadeIn(bg_l), FadeIn(bg_r),
            FadeIn(fill_l), FadeIn(fill_r),
            FadeIn(train_label, shift=DOWN * 0.05),
            run_time=0.8,
        )
        # cumul ≈ 6.1 s

        # Epoch counter
        epoch_tracker = ValueTracker(0)
        epoch_num = DecimalNumber(
            0, num_decimal_places=0, font_size=22, color=TEXT_PRIMARY,
        )
        epoch_label = Text("Epoch ", font_size=22, color=TEXT_SECONDARY)
        epoch_label.set_backstroke(BG_DEEP, 3)
        epoch_counter_group = VGroup(epoch_label, epoch_num).arrange(RIGHT, buff=0.1)
        epoch_counter_group.next_to(VGroup(bg_l, bg_r), DOWN, buff=0.2)
        epoch_num.add_updater(
            lambda m: m.set_value(epoch_tracker.get_value())
        )

        self.add(epoch_counter_group)

        # Animate both bars growing to 100%
        target_width = bar_width - 0.08

        def update_fill_l(m, alpha):
            w = max(0.01, target_width * alpha)
            m.set_width(w, stretch=True)
            m.align_to(bg_l, LEFT).shift(RIGHT * 0.04)

        def update_fill_r(m, alpha):
            w = max(0.01, target_width * alpha)
            m.set_width(w, stretch=True)
            m.align_to(bg_r, LEFT).shift(RIGHT * 0.04)

        pct_l = Text("100%", font_size=18, color=AMBER_LIGHT)
        pct_l.set_backstroke(BG_DEEP, 3)
        pct_l.next_to(bg_l, RIGHT, buff=0.12)
        pct_r = Text("100%", font_size=18, color=LAVENDER_LIGHT)
        pct_r.set_backstroke(BG_DEEP, 3)
        pct_r.next_to(bg_r, RIGHT, buff=0.12)

        self.play(
            UpdateFromAlphaFunc(fill_l, update_fill_l),
            UpdateFromAlphaFunc(fill_r, update_fill_r),
            epoch_tracker.animate.set_value(200),
            run_time=3.0,
            rate_func=smooth,
        )
        self.play(
            FadeIn(pct_l, shift=LEFT * 0.05),
            FadeIn(pct_r, shift=LEFT * 0.05),
            run_time=0.6,
        )
        epoch_num.clear_updaters()
        # cumul ≈ 9.7 s

        # Pulse both bars to emphasise identity
        self.play(
            Indicate(fill_l, scale_factor=1.0, color=AMBER_LIGHT),
            Indicate(fill_r, scale_factor=1.0, color=LAVENDER_LIGHT),
            run_time=0.8,
        )
        self.wait(0.5)
        # cumul ≈ 11.0 s

        # ══════════════════════════════════════════════════════════
        # BEAT 3  Reveal divergent internals + cross out capacity
        #         (11.0 → ~22.741 s)
        # ══════════════════════════════════════════════════════════

        # Fade bars + epoch + arrows + scatter to focus on networks
        fade_beat2 = VGroup(
            bg_l, fill_l, bg_r, fill_r,
            train_label, epoch_counter_group,
            pct_l, pct_r,
            arrow_left, arrow_right, scatter_group,
        )
        # Also fade the "Same corrupted data" label if still on screen
        remaining_top = [m for m in self.mobjects if m not in [
            net_left, net_right, *fade_beat2,
        ]]

        self.play(
            FadeOut(fade_beat2),
            *[FadeOut(m) for m in remaining_top],
            net_left.animate.move_to(LEFT * 3.0 + UP * 0.3),
            net_right.animate.move_to(RIGHT * 3.0 + UP * 0.3),
            run_time=1.5,
        )
        # cumul ≈ 12.5 s

        # Left network internal: lookup table grid (memorization)
        lookup_grid = VGroup()
        for r in range(4):
            for c in range(5):
                cell = Square(side_length=0.28)
                cell.set_stroke(AMBER_DARK, 1)
                rng_val = rng.random()
                cell.set_fill(
                    interpolate_color(BG_SURFACE, AMBER_LIGHT, rng_val),
                    0.8,
                )
                cell.shift(RIGHT * c * 0.32 + DOWN * r * 0.32)
                lookup_grid.add(cell)
        lookup_grid.move_to(net_left[0].get_center())

        lookup_label = Text(
            "Lookup table", font_size=18, color=AMBER,
        )
        lookup_label.set_backstroke(BG_DEEP, 3)
        lookup_label.next_to(lookup_grid, DOWN, buff=0.2)

        # Right network internal: smooth curve + exception markers
        internal_axes = Axes(
            x_range=(-2, 2, 1), y_range=(-1, 1.5, 0.5),
            width=2.4, height=1.6,
            axis_config=dict(stroke_color=STROKE_DIM, stroke_width=1),
        )
        internal_axes.move_to(net_right[0].get_center())

        smooth_curve = internal_axes.get_graph(
            lambda x: 0.8 * np.tanh(x), color=LAVENDER_LIGHT,
        ).set_stroke(width=3)

        exception_xs = [-1.2, 0.7, 1.5]
        exception_dots = VGroup(*[
            Dot(
                internal_axes.c2p(ex, 0.8 * np.tanh(ex) + rng.uniform(-0.3, 0.3)),
                radius=0.06, color=NEGATIVE,
            ).set_stroke(NEGATIVE, 1.5)
            for ex in exception_xs
        ])

        smooth_label = Text(
            "Smooth rule + exceptions", font_size=18, color=LAVENDER,
        )
        smooth_label.set_backstroke(BG_DEEP, 3)
        smooth_label.next_to(internal_axes, DOWN, buff=0.2)

        # Reveal internals: transform network layers into their strategies
        self.play(
            FadeOut(net_left[0]),
            FadeIn(lookup_grid, shift=UP * 0.1),
            FadeIn(lookup_label, shift=UP * 0.06),
            run_time=1.5,
        )
        self.play(
            FadeOut(net_right[0]),
            FadeIn(internal_axes),
            ShowCreation(smooth_curve),
            FadeIn(exception_dots),
            FadeIn(smooth_label, shift=UP * 0.06),
            run_time=1.8,
        )
        # cumul ≈ 15.8 s

        # VS divider
        vs_text = Text("vs", font_size=36, color=TEXT_MUTED)
        vs_text.set_backstroke(BG_DEEP, 5)
        vs_text.move_to(UP * 0.3)
        self.play(FadeIn(vs_text, scale=1.3), run_time=0.6)
        # cumul ≈ 16.4 s

        # "Capacity bottleneck" label with red cross
        bottleneck_label = Text(
            "Capacity bottleneck?", font_size=28, color=TEXT_PRIMARY,
        )
        bottleneck_label.set_backstroke(BG_DEEP, 4)
        bottleneck_label.move_to(DOWN * 2.5)

        self.play(Write(bottleneck_label), run_time=1.0)
        self.wait(0.4)
        # cumul ≈ 17.8 s

        # Red cross overlay
        cross = VGroup(
            Line(DL * 0.55, UR * 0.55),
            Line(UL * 0.55, DR * 0.55),
        )
        cross.set_stroke(NEGATIVE, 5)
        cross.move_to(bottleneck_label)
        self.play(ShowCreation(cross), run_time=0.6)
        # cumul ≈ 18.4 s

        # Pivot text: the real question
        pivot_text = Text(
            "The real question is optimization",
            font_size=26, color=AMBER_LIGHT,
        )
        pivot_text.set_backstroke(BG_DEEP, 4)
        pivot_text.next_to(bottleneck_label, DOWN, buff=0.35)

        self.play(FadeIn(pivot_text, shift=UP * 0.12), run_time=1.2)
        # cumul ≈ 19.6 s

        # Camera tightens on the two strategies
        self.play(
            self.frame.animate.scale(0.9).move_to(UP * 0.2),
            run_time=1.8,
        )
        # cumul ≈ 21.4 s

        # Ambient pulse on the two internals before handoff
        lookup_grid._t = 0.0

        def pulse_grid(m, dt):
            m._t += dt
            m.set_opacity(0.75 + 0.15 * np.sin(m._t * 3))

        lookup_grid.add_updater(pulse_grid)
        smooth_curve._t = 0.0

        def pulse_curve(m, dt):
            m._t += dt
            m.set_stroke(opacity=0.75 + 0.15 * np.sin(m._t * 3 + 1))

        smooth_curve.add_updater(pulse_curve)

        self.wait(1.341)
        # cumul ≈ 22.741 s

        lookup_grid.clear_updaters()
        smooth_curve.clear_updaters()
