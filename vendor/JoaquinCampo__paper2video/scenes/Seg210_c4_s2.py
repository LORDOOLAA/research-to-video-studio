from manimlib import *
import numpy as np


class Seg210_c4_s2(Scene):
    """
    Problem-contrast: memorization vs generalization asymmetry.
    Dual-panel sweep showing training-fit time stays flat while
    validation-generalization time explodes as data shrinks.
    Target duration: 20.075 s
    """

    def construct(self):
        # ── palette ───────────────────────────────────────────────
        TRAIN_BLUE = BLUE_C
        VAL_GREEN = GREEN_C
        SCAN_CYAN = "#00E5FF"
        AXIS_GREY = GREY_B
        GOLD = "#FFD700"
        DIVERGE_RED = "#FF6B6B"

        np.random.seed(210)

        # ════════════════════════════════════════════════════════════
        # BEAT 1 – Inherited data-fraction chart splits into two panels
        # ≈ 6.0 s
        # ════════════════════════════════════════════════════════════

        # Simulated inherited chart from c4-s1: data fraction vs time
        chart_w, chart_h = 5.0, 3.0
        chart_rect = Rectangle(
            width=chart_w, height=chart_h,
            stroke_color=AXIS_GREY, stroke_width=2,
            fill_color=GREY_E, fill_opacity=0.3,
        )
        x_label = Text("data fraction →", font_size=16, color=GREY_A)
        x_label.next_to(chart_rect, DOWN, buff=0.15)
        y_label = Text("time", font_size=16, color=GREY_A)
        y_label.rotate(PI / 2)
        y_label.next_to(chart_rect, LEFT, buff=0.15)
        chart_title = Text("Grokking delay vs data", font_size=22, color=WHITE)
        chart_title.set_backstroke(BLACK, 4)
        chart_title.next_to(chart_rect, UP, buff=0.2)

        chart_group = VGroup(chart_rect, x_label, y_label, chart_title)
        self.play(FadeIn(chart_group, shift=UP * 0.3), run_time=1.0)
        # cumulative ≈ 1.0 s

        # Vertical divider splits chart
        divider = Line(
            chart_rect.get_top(),
            chart_rect.get_bottom(),
            stroke_color=WHITE, stroke_width=2,
        )
        self.play(ShowCreation(divider), run_time=0.6)
        # cumulative ≈ 1.6 s

        # Split into two panels
        panel_w = 5.0
        panel_h = 3.0
        panel_gap = 0.6

        # Left panel
        left_panel = Rectangle(
            width=panel_w, height=panel_h,
            stroke_color=TRAIN_BLUE, stroke_width=2,
            fill_color=GREY_E, fill_opacity=0.15,
        )
        left_panel.move_to(LEFT * (panel_w / 2 + panel_gap / 2))

        left_title = Text("Training fit time", font_size=20, color=TRAIN_BLUE)
        left_title.set_backstroke(BLACK, 4)
        left_title.next_to(left_panel, UP, buff=0.15)

        # Right panel
        right_panel = Rectangle(
            width=panel_w, height=panel_h,
            stroke_color=VAL_GREEN, stroke_width=2,
            fill_color=GREY_E, fill_opacity=0.15,
        )
        right_panel.move_to(RIGHT * (panel_w / 2 + panel_gap / 2))

        right_title = Text("Validation gen. time", font_size=20, color=VAL_GREEN)
        right_title.set_backstroke(BLACK, 4)
        right_title.next_to(right_panel, UP, buff=0.15)

        # Transform chart → two panels
        self.play(
            FadeOut(chart_title),
            FadeOut(x_label),
            FadeOut(y_label),
            ReplacementTransform(chart_rect, left_panel),
            ReplacementTransform(divider, right_panel),
            run_time=1.5,
        )
        self.play(
            FadeIn(left_title, shift=DOWN * 0.1),
            FadeIn(right_title, shift=DOWN * 0.1),
            run_time=0.6,
        )
        # cumulative ≈ 3.7 s

        # Axis labels for both panels
        panels_x_labels = VGroup()
        for panel in [left_panel, right_panel]:
            lbl = Text("data fraction →", font_size=14, color=GREY_A)
            lbl.next_to(panel, DOWN, buff=0.1)
            panels_x_labels.add(lbl)

        panels_y_labels = VGroup()
        for panel in [left_panel, right_panel]:
            lbl = Text("time ↑", font_size=14, color=GREY_A)
            lbl.rotate(PI / 2)
            lbl.next_to(panel, LEFT, buff=0.08)
            panels_y_labels.add(lbl)

        self.play(
            FadeIn(panels_x_labels),
            FadeIn(panels_y_labels),
            run_time=0.5,
        )
        # cumulative ≈ 4.2 s

        # ════════════════════════════════════════════════════════════
        # BEAT 2 – Draw the two contrasting curves
        # ≈ 6.0 s
        # ════════════════════════════════════════════════════════════

        n_pts = 80

        # Training fit time curve: nearly flat / slightly decreasing
        # x goes from 1.0 (full data) on left to 0.1 (little data) on right
        # but visually: left edge of panel = low fraction, right = high fraction
        def make_curve_pts(panel, ys):
            """Map normalized xs (0..1) and ys (0..1) onto panel coords."""
            bl = panel.get_corner(DL) + np.array([0.15, 0.15, 0])
            tr = panel.get_corner(UR) + np.array([-0.15, -0.15, 0])
            w = tr[0] - bl[0]
            h = tr[1] - bl[1]
            xs_norm = np.linspace(0, 1, len(ys))
            pts = []
            for xn, yn in zip(xs_norm, ys):
                pts.append(np.array([bl[0] + xn * w, bl[1] + yn * h, 0]))
            return pts

        # Training curve: nearly flat with slight dip at low data fractions
        # x=0 is low data, x=1 is high data
        t_xs = np.linspace(0, 1, n_pts)
        train_ys = 0.3 + 0.05 * np.sin(np.pi * t_xs) - 0.08 * t_xs
        # Normalize to 0..1
        train_ys = (train_ys - train_ys.min()) / (train_ys.max() - train_ys.min())
        train_ys = 0.15 + 0.2 * train_ys  # keep it in a flat band

        train_pts = make_curve_pts(left_panel, train_ys)
        train_curve = VMobject(stroke_color=TRAIN_BLUE, stroke_width=3)
        train_curve.set_points_smoothly(train_pts)

        # Validation curve: explodes at low data fractions
        val_ys_raw = 0.15 + 0.05 * t_xs + 0.8 * np.exp(-4.0 * t_xs)
        val_ys = (val_ys_raw - val_ys_raw.min()) / (val_ys_raw.max() - val_ys_raw.min())
        val_ys = 0.1 + 0.8 * val_ys

        val_pts = make_curve_pts(right_panel, val_ys)
        val_curve = VMobject(stroke_color=VAL_GREEN, stroke_width=3)
        val_curve.set_points_smoothly(val_pts)

        # Draw curves simultaneously
        self.play(
            ShowCreation(train_curve),
            ShowCreation(val_curve),
            run_time=2.5,
        )
        # cumulative ≈ 6.7 s

        # Annotations on curves
        flat_label = Text("~constant", font_size=16, color=TRAIN_BLUE, weight="BOLD")
        flat_label.set_backstroke(BLACK, 4)
        flat_label.next_to(train_curve.get_point_from_function(0.5), UP, buff=0.2)

        explode_label = Text("explodes!", font_size=16, color=DIVERGE_RED, weight="BOLD")
        explode_label.set_backstroke(BLACK, 4)
        # Place near the high end of val curve (low data fraction)
        explode_label.next_to(val_curve.get_point_from_function(0.12), RIGHT, buff=0.15)

        self.play(
            FadeIn(flat_label, shift=DOWN * 0.1),
            run_time=0.7,
        )
        self.play(
            FadeIn(explode_label, scale=1.2),
            run_time=0.7,
        )
        # cumulative ≈ 8.1 s

        self.wait(0.4)
        # cumulative ≈ 8.5 s

        # ════════════════════════════════════════════════════════════
        # BEAT 3 – Synchronized cyan scan-line sweeps both panels
        # ≈ 7.5 s
        # ════════════════════════════════════════════════════════════

        # Build scan lines for each panel
        def make_scanline(panel):
            bl = panel.get_corner(DL) + np.array([0.15, 0.1, 0])
            tl = panel.get_corner(UL) + np.array([0.15, -0.1, 0])
            line = Line(bl, tl, stroke_color=SCAN_CYAN, stroke_width=2.5)
            line.set_opacity(0.8)
            return line

        scan_left = make_scanline(left_panel)
        scan_right = make_scanline(right_panel)

        # Position at right edge (high data fraction)
        left_bl = left_panel.get_corner(DL) + np.array([0.15, 0, 0])
        left_br = left_panel.get_corner(DR) + np.array([-0.15, 0, 0])
        right_bl = right_panel.get_corner(DL) + np.array([0.15, 0, 0])
        right_br = right_panel.get_corner(DR) + np.array([-0.15, 0, 0])

        scan_left.shift(RIGHT * (left_br[0] - left_bl[0]))
        scan_right.shift(RIGHT * (right_br[0] - right_bl[0]))

        # Projection dots on curves
        train_dot = Dot(radius=0.08, color=SCAN_CYAN, fill_opacity=1.0)
        train_dot.set_glow_factor(0.5)
        val_dot = Dot(radius=0.08, color=SCAN_CYAN, fill_opacity=1.0)
        val_dot.set_glow_factor(0.5)

        # Place dots at starting position (right edge = high data fraction)
        train_dot.move_to(train_curve.get_point_from_function(1.0))
        val_dot.move_to(val_curve.get_point_from_function(1.0))

        self.play(
            FadeIn(scan_left),
            FadeIn(scan_right),
            FadeIn(train_dot, scale=0.5),
            FadeIn(val_dot, scale=0.5),
            run_time=0.6,
        )
        # cumulative ≈ 9.1 s

        # Sweep from right (high data) to left (low data)
        sweep_range = left_br[0] - left_bl[0]

        sweep_tracker = ValueTracker(1.0)  # 1.0 = right edge, 0.0 = left edge

        def update_scan_system(alpha):
            """Update positions for a given alpha (1→0)."""
            # Scan lines
            x_off_left = alpha * sweep_range
            x_off_right = alpha * (right_br[0] - right_bl[0])

            left_base = left_panel.get_corner(DL) + np.array([0.15, 0.1, 0])
            right_base = right_panel.get_corner(DL) + np.array([0.15, 0.1, 0])

            scan_left.move_to(
                (left_base + (left_panel.get_corner(UL) + np.array([0.15, -0.1, 0]))) / 2
                + RIGHT * x_off_left
            )
            scan_right.move_to(
                (right_base + (right_panel.get_corner(UL) + np.array([0.15, -0.1, 0]))) / 2
                + RIGHT * x_off_right
            )

            # Dots track curves
            t_param = max(0.001, min(alpha, 0.999))
            train_dot.move_to(train_curve.get_point_from_function(t_param))
            val_dot.move_to(val_curve.get_point_from_function(t_param))

        # Animate the sweep
        sweep_duration = 4.5
        self.play(
            UpdateFromAlphaFunc(
                sweep_tracker,
                lambda m, a: update_scan_system(1.0 - a),
            ),
            run_time=sweep_duration,
            rate_func=linear,
        )
        # cumulative ≈ 13.6 s

        # Pause at low-data end for emphasis
        self.wait(0.4)
        # cumulative ≈ 14.0 s

        # Flash the divergence
        self.play(
            val_dot.animate.set_color(DIVERGE_RED).scale(1.5),
            train_dot.animate.set_color(GOLD).scale(1.3),
            run_time=0.6,
        )
        self.play(
            val_dot.animate.scale(1 / 1.5),
            train_dot.animate.scale(1 / 1.3),
            run_time=0.4,
        )
        # cumulative ≈ 15.0 s

        # ════════════════════════════════════════════════════════════
        # BEAT 4 – Merge into single divergence chart + conclusion
        # ≈ 5.075 s
        # ════════════════════════════════════════════════════════════

        # Fade out scan apparatus and labels
        self.play(
            FadeOut(scan_left),
            FadeOut(scan_right),
            FadeOut(train_dot),
            FadeOut(val_dot),
            FadeOut(flat_label),
            FadeOut(explode_label),
            FadeOut(panels_x_labels),
            FadeOut(panels_y_labels),
            run_time=0.6,
        )
        # cumulative ≈ 15.6 s

        # Merge panels into single centered chart
        merged_panel = Rectangle(
            width=8.0, height=3.5,
            stroke_color=AXIS_GREY, stroke_width=2,
            fill_color=GREY_E, fill_opacity=0.15,
        )
        merged_panel.move_to(DOWN * 0.2)

        merged_title = Text(
            "Training speed ≠ Rule learning",
            font_size=24, color=WHITE, weight="BOLD",
        )
        merged_title.set_backstroke(BLACK, 5)
        merged_title.next_to(merged_panel, UP, buff=0.2)

        # Rescale both curves into the merged panel
        def make_merged_curve(ys, color, panel):
            bl = panel.get_corner(DL) + np.array([0.3, 0.2, 0])
            tr = panel.get_corner(UR) + np.array([-0.3, -0.2, 0])
            w = tr[0] - bl[0]
            h = tr[1] - bl[1]
            xs_n = np.linspace(0, 1, len(ys))
            pts = [np.array([bl[0] + xn * w, bl[1] + yn * h, 0]) for xn, yn in zip(xs_n, ys)]
            c = VMobject(stroke_color=color, stroke_width=3)
            c.set_points_smoothly(pts)
            return c

        merged_train = make_merged_curve(train_ys, TRAIN_BLUE, merged_panel)
        merged_val = make_merged_curve(val_ys, DIVERGE_RED, merged_panel)

        # Merge x-axis label
        merged_x = Text("← less data    data fraction    more data →", font_size=14, color=GREY_A)
        merged_x.next_to(merged_panel, DOWN, buff=0.12)

        # Legend
        leg_train = VGroup(
            Line(ORIGIN, RIGHT * 0.4, stroke_color=TRAIN_BLUE, stroke_width=3),
            Text("train fit", font_size=14, color=TRAIN_BLUE),
        ).arrange(RIGHT, buff=0.1)
        leg_val = VGroup(
            Line(ORIGIN, RIGHT * 0.4, stroke_color=DIVERGE_RED, stroke_width=3),
            Text("val generalization", font_size=14, color=DIVERGE_RED),
        ).arrange(RIGHT, buff=0.1)
        legend = VGroup(leg_train, leg_val).arrange(RIGHT, buff=0.6)
        legend.next_to(merged_panel, DOWN, buff=0.4)

        # Animate the merge
        self.play(
            ReplacementTransform(left_panel, merged_panel),
            FadeOut(right_panel),
            FadeOut(left_title),
            FadeOut(right_title),
            ReplacementTransform(train_curve, merged_train),
            ReplacementTransform(val_curve, merged_val),
            FadeIn(merged_title, shift=DOWN * 0.1),
            run_time=1.8,
        )
        self.play(
            FadeIn(merged_x),
            FadeIn(legend, shift=UP * 0.1),
            run_time=0.6,
        )
        # cumulative ≈ 18.0 s

        # Highlight the divergence region with a shaded area at low-data end
        div_bl = merged_panel.get_corner(DL) + np.array([0.3, 0.2, 0])
        div_w = 2.0
        div_region = Rectangle(
            width=div_w, height=3.1,
            stroke_width=0,
            fill_color=DIVERGE_RED, fill_opacity=0.12,
        )
        div_region.move_to(np.array([div_bl[0] + div_w / 2, merged_panel.get_center()[1], 0]))

        decoupled_label = Text("decoupled!", font_size=20, color=GOLD, weight="BOLD")
        decoupled_label.set_backstroke(BLACK, 5)
        decoupled_label.move_to(div_region.get_center() + UP * 0.2)

        self.play(
            FadeIn(div_region),
            FadeIn(decoupled_label, scale=1.2),
            run_time=1.0,
        )
        # cumulative ≈ 19.0 s

        # Final glow on the title
        self.play(
            merged_title.animate.set_color(GOLD),
            run_time=0.7,
        )
        # cumulative ≈ 19.7 s

        self.wait(0.375)
        # cumulative ≈ 20.075 s
