from manimlib import *
import numpy as np


class Seg220_c4_s3(Scene):
    """
    Multi-operation generalization curves partitioned by symmetry,
    with an embedded commutativity proof-sketch showing the data-efficiency gap.
    Target duration: 24.171 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        TEAL = "#2EC4B6"
        CORAL = "#FF6B6B"
        GOLD = "#FFD700"
        PURPLE = "#A78BFA"
        AXIS_COLOR = GREY_A
        SYM_COLOR = "#34D399"
        ASYM_COLOR = "#F87171"

        np.random.seed(42)

        # ════════════════════════════════════════════════════════
        # BEAT 1 – FadeTransform single-operation sweep into
        #          multi-operation grid  (≈ 5.5 s)
        # ════════════════════════════════════════════════════════

        # Inherited single-op sweep chart (simplified from c4-s2)
        single_axes = Axes(
            x_range=(0, 1, 0.25), y_range=(0, 1, 0.25),
            width=5, height=3,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=2),
        )
        single_axes.center()
        sx_label = Text("Data fraction", font_size=18, color=GREY_B)
        sx_label.next_to(single_axes.x_axis, DOWN, buff=0.25)
        sy_label = Text("Val acc", font_size=18, color=GREY_B)
        sy_label.next_to(single_axes.y_axis, LEFT, buff=0.25)
        single_title = Text("Mod Addition", font_size=22, color=WHITE)
        single_title.set_backstroke(BLACK, 4)
        single_title.next_to(single_axes, UP, buff=0.3)

        def late_rise(x, shift=0.55, steepness=12.0):
            return np.clip(1.0 / (1.0 + np.exp(-steepness * (x - shift))), 0, 1)

        single_curve = single_axes.get_graph(
            lambda x: late_rise(x, 0.55), x_range=(0.05, 1.0), color=TEAL,
        )
        single_curve.set_stroke(width=3)

        single_chart = VGroup(single_axes, sx_label, sy_label, single_title, single_curve)
        self.add(single_chart)
        self.wait(0.3)
        # cumulative ≈ 0.3 s

        # Build wider multi-op axes (will host all four curves)
        multi_axes = Axes(
            x_range=(0, 1, 0.25), y_range=(0, 1, 0.25),
            width=10, height=4.5,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=2),
        )
        multi_axes.shift(DOWN * 0.3)
        mx_label = Text("Data fraction", font_size=20, color=GREY_B)
        mx_label.next_to(multi_axes.x_axis, DOWN, buff=0.3)
        my_label = Text("Validation accuracy", font_size=20, color=GREY_B)
        my_label.next_to(multi_axes.y_axis, LEFT, buff=0.3)
        multi_title = Text("Generalization across operations", font_size=26, color=WHITE)
        multi_title.set_backstroke(BLACK, 5)
        multi_title.next_to(multi_axes, UP, buff=0.35)

        multi_base = VGroup(multi_axes, mx_label, my_label, multi_title)

        self.play(
            FadeTransform(single_chart, multi_base),
            run_time=2.0,
        )
        self.wait(0.2)
        # cumulative ≈ 2.5 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Four operation curves drawn one by one (≈ 8.0 s)
        # ════════════════════════════════════════════════════════

        ops = [
            ("mod-add",   TEAL,   0.35, 14.0),   # symmetric, early
            ("mod-sub",   CORAL,  0.55, 12.0),    # asymmetric, later
            ("mod-div",   PURPLE, 0.60, 10.0),    # asymmetric, later still
            ("perm-prod", GOLD,   0.50, 11.0),    # asymmetric, mid
        ]

        curves = VGroup()
        labels = VGroup()
        for name, color, shift, steep in ops:
            curve = multi_axes.get_graph(
                lambda x, s=shift, st=steep: late_rise(x, s, st),
                x_range=(0.05, 1.0), color=color,
            )
            curve.set_stroke(width=3)
            curves.add(curve)

            lbl = Text(name, font_size=16, color=color)
            lbl.set_backstroke(BLACK, 4)
            # position label at the right end of the curve
            end_pt = multi_axes.c2p(0.98, late_rise(0.98, shift, steep))
            lbl.next_to(end_pt, RIGHT, buff=0.15)
            labels.add(lbl)

        # Draw each curve sequentially with its label
        for i, (curve, lbl) in enumerate(zip(curves, labels)):
            self.play(
                ShowCreation(curve),
                FadeIn(lbl, shift=LEFT * 0.1),
                run_time=1.6,
            )
            self.wait(0.15)
        # 4 × (1.6 + 0.15) = 7.0 s
        # cumulative ≈ 9.5 s

        self.wait(0.5)
        # cumulative ≈ 10.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Partition into Symmetric / Asymmetric columns
        #          with vertical divider  (≈ 8.0 s)
        # ════════════════════════════════════════════════════════

        # Grow a vertical divider down the center
        divider = DashedLine(
            multi_axes.c2p(0.5, 1.1), multi_axes.c2p(0.5, -0.15),
            dash_length=0.1, color=GREY_B, stroke_width=2,
        )
        self.play(ShowCreation(divider), run_time=1.0)
        # cumulative ≈ 11.0 s

        # Column headers
        sym_header = Text("Symmetric", font_size=22, color=SYM_COLOR, weight="BOLD")
        sym_header.set_backstroke(BLACK, 4)
        sym_header.next_to(multi_axes.c2p(0.2, 1.05), UP, buff=0.15)

        asym_header = Text("Asymmetric", font_size=22, color=ASYM_COLOR, weight="BOLD")
        asym_header.set_backstroke(BLACK, 4)
        asym_header.next_to(multi_axes.c2p(0.75, 1.05), UP, buff=0.15)

        self.play(
            FadeIn(sym_header, shift=DOWN * 0.1),
            FadeIn(asym_header, shift=DOWN * 0.1),
            run_time=0.8,
        )
        # cumulative ≈ 11.8 s

        # Slide mod-add label into symmetric column, others into asymmetric
        # Highlight mod-add (symmetric) with green glow
        sym_box = SurroundingRectangle(
            labels[0], buff=0.08, color=SYM_COLOR, stroke_width=2,
        )
        self.play(ShowCreation(sym_box), run_time=0.6)
        # cumulative ≈ 12.4 s

        # Group the asymmetric labels together and box them
        asym_group = VGroup(labels[1], labels[2], labels[3])
        asym_box = SurroundingRectangle(
            asym_group, buff=0.1, color=ASYM_COLOR, stroke_width=2,
        )
        self.play(ShowCreation(asym_box), run_time=0.6)
        # cumulative ≈ 13.0 s

        # Small "a ○ b = b ○ a" equation near symmetric header
        comm_eq = Tex(
            R"a \circ b = b \circ a",
            font_size=28, color=SYM_COLOR,
        )
        comm_eq.set_backstroke(BLACK, 4)
        comm_eq.next_to(sym_header, DOWN, buff=0.15)

        self.play(FadeIn(comm_eq, shift=UP * 0.1), run_time=0.7)
        self.wait(0.3)
        # cumulative ≈ 14.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 4 – Commutativity proof-sketch: why symmetric ops
        #          need less data  (≈ 6.5 s)
        # ════════════════════════════════════════════════════════

        # Shrink the chart to the left half
        chart_group = VGroup(
            multi_base, curves, labels, divider,
            sym_header, asym_header, sym_box, asym_box, comm_eq,
        )
        self.play(
            chart_group.animate.scale(0.55).to_edge(LEFT, buff=0.3),
            run_time=1.2,
        )
        # cumulative ≈ 15.2 s

        # Build a small 5×5 input-pair grid on the right
        grid_size = 5
        cell_w = 0.42
        grid = VGroup()
        grid_center = RIGHT * 3.0 + DOWN * 0.2

        for r in range(grid_size):
            for c in range(grid_size):
                cell = Square(
                    side_length=cell_w,
                    stroke_color=GREY_C, stroke_width=1,
                    fill_color=BLACK, fill_opacity=0.3,
                )
                cell.move_to(
                    grid_center
                    + RIGHT * (c - grid_size / 2 + 0.5) * cell_w
                    + DOWN * (r - grid_size / 2 + 0.5) * cell_w
                )
                grid.add(cell)

        # Row/col headers: a, b
        a_lbl = Tex("a", font_size=22, color=GREY_B)
        a_lbl.next_to(grid, LEFT, buff=0.2)
        b_lbl = Tex("b", font_size=22, color=GREY_B)
        b_lbl.next_to(grid, UP, buff=0.2)

        grid_title = Text("Input pairs (a, b)", font_size=20, color=WHITE)
        grid_title.set_backstroke(BLACK, 4)
        grid_title.next_to(grid, UP, buff=0.55)

        self.play(
            LaggedStart(
                *[FadeIn(cell, scale=0.7) for cell in grid],
                lag_ratio=0.02,
            ),
            FadeIn(a_lbl), FadeIn(b_lbl), FadeIn(grid_title),
            run_time=1.5,
        )
        # cumulative ≈ 16.7 s

        # Highlight diagonal (a,b) = (b,a) pairs with symmetric color
        # For symmetric ops: (a,b) and (b,a) carry the same info
        upper_cells = []
        lower_cells = []
        for r in range(grid_size):
            for c in range(grid_size):
                idx = r * grid_size + c
                if c > r:
                    upper_cells.append(grid[idx])
                elif c < r:
                    lower_cells.append(grid[idx])

        # Color upper triangle green (the "unique" pairs)
        self.play(
            *[cell.animate.set_fill(SYM_COLOR, opacity=0.4) for cell in upper_cells],
            run_time=0.8,
        )
        # cumulative ≈ 17.5 s

        # Color lower triangle as redundant (red-ish, faded)
        self.play(
            *[cell.animate.set_fill(ASYM_COLOR, opacity=0.15) for cell in lower_cells],
            run_time=0.8,
        )
        # cumulative ≈ 18.3 s

        # Arrow from lower to upper with "redundant" label
        mirror_arrow = Arrow(
            grid_center + DOWN * 0.6 + LEFT * 0.6,
            grid_center + UP * 0.6 + RIGHT * 0.6,
            stroke_color=SYM_COLOR, stroke_width=2, buff=0.1,
        )
        mirror_label = Text("= same info", font_size=16, color=SYM_COLOR)
        mirror_label.set_backstroke(BLACK, 4)
        mirror_label.next_to(mirror_arrow, RIGHT, buff=0.1)

        self.play(
            GrowArrow(mirror_arrow),
            FadeIn(mirror_label, shift=LEFT * 0.1),
            run_time=1.0,
        )
        # cumulative ≈ 19.3 s

        # Efficiency annotation: "~2× data efficiency"
        eff_label = Text("~2× data efficiency", font_size=22, color=GOLD, weight="BOLD")
        eff_label.set_backstroke(BLACK, 5)
        eff_label.next_to(grid, DOWN, buff=0.5)

        self.play(FadeIn(eff_label, shift=UP * 0.15), run_time=0.8)
        self.wait(0.5)
        # cumulative ≈ 20.6 s

        # ════════════════════════════════════════════════════════
        # BEAT 5 – Return to full chart view, highlight gap (≈ 3.571 s)
        # ════════════════════════════════════════════════════════

        # Fade out the proof-sketch
        proof_group = VGroup(
            grid, a_lbl, b_lbl, grid_title,
            mirror_arrow, mirror_label, eff_label,
        )
        self.play(FadeOut(proof_group, shift=RIGHT * 0.5), run_time=0.8)
        # cumulative ≈ 21.4 s

        # Restore chart to center
        self.play(
            chart_group.animate.scale(1 / 0.55).center(),
            run_time=1.2,
        )
        # cumulative ≈ 22.6 s

        # Pulse the data-efficiency gap: flash the symmetric curve
        self.play(
            curves[0].animate.set_stroke(width=6, color=WHITE),
            run_time=0.4,
        )
        self.play(
            curves[0].animate.set_stroke(width=3, color=TEAL),
            run_time=0.4,
        )
        # cumulative ≈ 23.4 s

        # Hold for transition to c4-s4
        self.wait(0.771)
        # cumulative ≈ 24.171 s
