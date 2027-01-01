from manimlib import *
import numpy as np


class Seg150_c3_s3(Scene):
    """Two-phase spatial progression: discrete memorisation grid → smooth
    generalisation surface, connected by an optimisation path.
    Demonstrates that internal representations reorganise, not reset.

    Target duration: 24.469 s
    """

    # ── colour palette (c3 chapter) ──
    LOSS_RED      = RED_C
    ACC_BLUE      = BLUE_C
    GHOST_ALPHA   = 0.20
    GRID_COLOR    = TEAL_B
    KEY_COLOR     = GREEN_B
    VAL_COLOR     = YELLOW
    PATH_COLOR    = "#FFD700"
    SURFACE_COLOR = BLUE_D
    SURF_ACCENT   = BLUE_B
    LABEL_COLOR   = GREY_A

    # ── timing budget (total = 24.469 s) ──
    T_GHOST       = 1.5   # ghost curves from c3-s2
    T_SHIFT_LEFT  = 1.0   # shift ghosts aside
    T_PHASE1_TTL  = 1.2   # Phase 1 title
    T_GRID_BUILD  = 2.8   # 2×3 key-value grid
    T_HOLD_GRID   = 1.0   # hold on memorisation
    T_PATH_DRAW   = 2.5   # optimisation path
    T_PRESSURE    = 1.5   # inductive pressure label
    T_PHASE2_TTL  = 1.2   # Phase 2 title
    T_SURFACE     = 3.0   # generalisation surface
    T_DOTS_FLOW   = 2.0   # discrete dots → smooth interpolation
    T_REORG       = 2.5   # reorganisation pulse
    T_HOLD_FINAL  = 2.269 # final hold
    T_EXIT        = 2.0   # fade out

    def construct(self):
        # ════════════════════════════════════════════════════════
        # BEAT 1 – Ghost curves from c3-s2 (continuity anchor)
        # ≈ 2.5 s
        # ════════════════════════════════════════════════════════

        # Simplified loss + accuracy curves as continuity anchor
        loss_pts = [
            np.array([-5.5, 2.0, 0]),
            np.array([-3.5, 0.5, 0]),
            np.array([-1.5, 0.0, 0]),
            np.array([0.5, -0.3, 0]),
            np.array([2.5, -0.5, 0]),
            np.array([4.5, -0.6, 0]),
        ]
        acc_pts = [
            np.array([-5.5, -2.5, 0]),
            np.array([-3.5, -2.0, 0]),
            np.array([-1.5, -1.2, 0]),
            np.array([0.5, 0.0, 0]),
            np.array([2.5, 1.0, 0]),
            np.array([4.5, 1.8, 0]),
        ]

        loss_curve = VMobject(stroke_color=self.LOSS_RED, stroke_width=3)
        loss_curve.set_points_smoothly(loss_pts)

        acc_curve = VMobject(stroke_color=self.ACC_BLUE, stroke_width=3)
        acc_curve.set_points_smoothly(acc_pts)

        curves = VGroup(loss_curve, acc_curve)
        curves.center().scale(0.6)

        self.add(curves)

        # Fade both to ghost outlines
        self.play(
            loss_curve.animate.set_stroke(opacity=self.GHOST_ALPHA),
            acc_curve.animate.set_stroke(opacity=self.GHOST_ALPHA),
            run_time=self.T_GHOST,
        )
        # cumulative ≈ 1.5 s

        # Shift ghosted curves to top-left corner
        self.play(
            curves.animate.scale(0.4).to_corner(UL, buff=0.4),
            run_time=self.T_SHIFT_LEFT,
        )
        # cumulative ≈ 2.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Phase 1: Lookup table (memorisation grid)
        # ≈ 5.0 s
        # ════════════════════════════════════════════════════════

        phase1_title = Text(
            "Phase 1: Lookup Table", font_size=28,
            color=self.GRID_COLOR, weight="BOLD",
        )
        phase1_title.set_backstroke(BLACK, 4)
        phase1_title.move_to(LEFT * 3.0 + UP * 2.8)

        self.play(FadeIn(phase1_title, shift=DOWN * 0.15), run_time=self.T_PHASE1_TTL)
        # cumulative ≈ 3.7 s

        # 2×3 grid of key→value pair boxes
        grid = VGroup()
        keys_text = ["x₁", "x₂", "x₃", "x₄", "x₅", "x₆"]
        vals_text = ["y₁", "y₂", "y₃", "y₄", "y₅", "y₆"]

        for row in range(2):
            for col in range(3):
                idx = row * 3 + col
                # Key box
                key_box = RoundedRectangle(
                    width=0.7, height=0.5, corner_radius=0.08,
                    stroke_color=self.KEY_COLOR, stroke_width=2,
                )
                key_box.set_fill(self.KEY_COLOR, opacity=0.15)
                key_lbl = Text(keys_text[idx], font_size=18, color=self.KEY_COLOR)
                key_lbl.move_to(key_box)

                # Arrow
                arrow = Tex(R"\to", font_size=24, color=GREY_B)

                # Value box
                val_box = RoundedRectangle(
                    width=0.7, height=0.5, corner_radius=0.08,
                    stroke_color=self.VAL_COLOR, stroke_width=2,
                )
                val_box.set_fill(self.VAL_COLOR, opacity=0.15)
                val_lbl = Text(vals_text[idx], font_size=18, color=self.VAL_COLOR)
                val_lbl.move_to(val_box)

                pair = VGroup(key_box, key_lbl, arrow, val_box, val_lbl)
                pair.arrange(RIGHT, buff=0.12)
                grid.add(pair)

        # Arrange in 2×3 layout
        rows = VGroup()
        for r in range(2):
            row_group = VGroup(*[grid[r * 3 + c] for c in range(3)])
            row_group.arrange(RIGHT, buff=0.4)
            rows.add(row_group)
        rows.arrange(DOWN, buff=0.35)
        rows.move_to(LEFT * 3.0 + DOWN * 0.2)

        self.play(
            LaggedStart(
                *(GrowFromCenter(pair) for pair in grid),
                lag_ratio=0.12,
            ),
            run_time=self.T_GRID_BUILD,
        )
        # cumulative ≈ 6.5 s

        self.wait(self.T_HOLD_GRID)
        # cumulative ≈ 7.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Optimisation path connecting phases
        # ≈ 4.0 s
        # ════════════════════════════════════════════════════════

        # Wavy dashed yellow path from left region to right region
        path_pts = [
            LEFT * 0.8 + DOWN * 0.2,
            LEFT * 0.2 + UP * 0.3,
            RIGHT * 0.4 + DOWN * 0.1,
            RIGHT * 1.0 + UP * 0.2,
            RIGHT * 1.6 + DOWN * 0.3,
            RIGHT * 2.2 + UP * 0.1,
        ]
        opt_path = VMobject(
            stroke_color=self.PATH_COLOR, stroke_width=3,
        )
        opt_path.set_points_smoothly(path_pts)

        opt_path_dashed = DashedVMobject(opt_path, num_dashes=18)
        opt_path_dashed.move_to(ORIGIN + DOWN * 0.2)

        # Small gradient descent icon: a ball on a slope
        gd_ball = Dot(radius=0.1, color=self.PATH_COLOR, fill_opacity=0.9)
        gd_ball.move_to(opt_path_dashed.get_start())

        pressure_label = Text(
            "inductive pressure", font_size=20, color=self.PATH_COLOR,
        )
        pressure_label.set_backstroke(BLACK, 4)
        pressure_label.next_to(opt_path_dashed, DOWN, buff=0.35)

        # Small downward arrow icon beside the label
        gd_arrow = Arrow(
            ORIGIN, DOWN * 0.4,
            stroke_color=self.PATH_COLOR, stroke_width=2, buff=0,
        )
        gd_arrow.next_to(pressure_label, LEFT, buff=0.2)

        self.play(
            ShowCreation(opt_path_dashed),
            MoveAlongPath(gd_ball, opt_path, run_time=self.T_PATH_DRAW),
            run_time=self.T_PATH_DRAW,
        )
        # cumulative ≈ 10.0 s

        self.play(
            FadeIn(pressure_label, shift=UP * 0.1),
            GrowArrow(gd_arrow),
            run_time=self.T_PRESSURE,
        )
        # cumulative ≈ 11.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 4 – Phase 2: Smooth generalisation surface
        # ≈ 4.2 s
        # ════════════════════════════════════════════════════════

        phase2_title = Text(
            "Phase 2: Generalisation", font_size=28,
            color=self.SURF_ACCENT, weight="BOLD",
        )
        phase2_title.set_backstroke(BLACK, 4)
        phase2_title.move_to(RIGHT * 3.2 + UP * 2.8)

        self.play(FadeIn(phase2_title, shift=DOWN * 0.15), run_time=self.T_PHASE2_TTL)
        # cumulative ≈ 12.7 s

        # Build a smooth parametric surface as a mesh of curves
        surface_curves = VGroup()
        n_u, n_v = 8, 8
        cx, cy = 3.2, -0.2  # center of surface region

        def surface_fn(u, v):
            """Simple 2D wave surface for visual effect."""
            x = cx + (u - 0.5) * 3.0
            y = cy + (v - 0.5) * 2.8
            z = 0.3 * np.sin(u * TAU) * np.cos(v * TAU)
            return np.array([x, y + z, 0])

        # Horizontal curves
        for i in range(n_u):
            u = i / (n_u - 1)
            pts = [surface_fn(u, v / (n_v - 1)) for v in range(n_v)]
            curve = VMobject(
                stroke_color=self.SURFACE_COLOR,
                stroke_width=1.5,
                stroke_opacity=0.7,
            )
            curve.set_points_smoothly(pts)
            surface_curves.add(curve)

        # Vertical curves
        for j in range(n_v):
            v = j / (n_v - 1)
            pts = [surface_fn(u / (n_u - 1), v) for u in range(n_u)]
            curve = VMobject(
                stroke_color=self.SURF_ACCENT,
                stroke_width=1.5,
                stroke_opacity=0.5,
            )
            curve.set_points_smoothly(pts)
            surface_curves.add(curve)

        self.play(
            LaggedStart(
                *(ShowCreation(c) for c in surface_curves),
                lag_ratio=0.04,
            ),
            run_time=self.T_SURFACE,
        )
        # cumulative ≈ 15.7 s

        # ════════════════════════════════════════════════════════
        # BEAT 5 – Discrete dots morph to smooth interpolation
        # ≈ 2.0 s
        # ════════════════════════════════════════════════════════

        # Place discrete dots on grid side
        np.random.seed(42)
        discrete_dots = VGroup()
        for pair in grid:
            center = pair.get_center()
            dot = Dot(center, radius=0.08, color=self.KEY_COLOR, fill_opacity=0.9)
            discrete_dots.add(dot)

        # Target positions: spread smoothly on surface
        smooth_targets = VGroup()
        for i, dot in enumerate(discrete_dots):
            u = (i % 3 + 0.5) / 3
            v = (i // 3 + 0.5) / 2
            pos = surface_fn(u, v)
            target = Dot(pos, radius=0.08, color=self.SURF_ACCENT, fill_opacity=0.9)
            smooth_targets.add(target)

        self.play(
            LaggedStart(*(FadeIn(d, scale=0.5) for d in discrete_dots), lag_ratio=0.08),
            run_time=0.5,
        )
        self.play(
            *[Transform(d, t) for d, t in zip(discrete_dots, smooth_targets)],
            run_time=self.T_DOTS_FLOW - 0.5,
        )
        # cumulative ≈ 17.7 s

        # ════════════════════════════════════════════════════════
        # BEAT 6 – Reorganisation pulse (not reset)
        # ≈ 2.5 s
        # ════════════════════════════════════════════════════════

        # Flash the grid boxes, then flash the surface mesh to show continuity
        self.play(
            *[
                pair[0].animate.set_stroke(WHITE, width=4)
                for pair in grid
            ],
            run_time=0.6,
        )
        self.play(
            *[
                pair[0].animate.set_stroke(self.KEY_COLOR, width=2)
                for pair in grid
            ],
            *[
                c.animate.set_stroke(width=3, opacity=1.0)
                for c in surface_curves[:n_u]
            ],
            run_time=0.7,
        )

        # A connecting arrow showing reorganisation, not reset
        reorg_label = Text(
            "reorganise, not reset", font_size=22,
            color=WHITE, weight="BOLD",
        )
        reorg_label.set_backstroke(BLACK, 5)
        reorg_label.move_to(DOWN * 2.8)

        self.play(
            FadeIn(reorg_label, shift=UP * 0.15),
            *[
                c.animate.set_stroke(width=1.5, opacity=0.7)
                for c in surface_curves[:n_u]
            ],
            run_time=self.T_REORG - 1.3,
        )
        # cumulative ≈ 20.2 s

        # ════════════════════════════════════════════════════════
        # HOLD + EXIT
        # ≈ 4.269 s
        # ════════════════════════════════════════════════════════

        self.wait(self.T_HOLD_FINAL)
        # cumulative ≈ 22.469 s

        all_objects = VGroup(
            curves, phase1_title, rows,
            opt_path_dashed, gd_ball, pressure_label, gd_arrow,
            phase2_title, surface_curves, discrete_dots,
            reorg_label,
        )

        self.play(FadeOut(all_objects), run_time=self.T_EXIT)
        # cumulative ≈ 24.469 s
