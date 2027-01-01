from manimlib import *
import numpy as np


class Seg360_c6_header(Scene):
    """
    Results-plot: corruption-vs-grokking grid metaphor into dynamic chart.
    6×6 grid of training samples → corrupt some red → show effect on
    late-rise validation curve → zoom into narrowed grokking regime.
    Target duration: 16.832 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        GREEN_CELL = "#4CAF50"
        RED_CELL = "#F44336"
        AXIS_COLOR = GREY_A
        TRAIN_COLOR = BLUE_C
        VAL_CLEAN = YELLOW
        VAL_CORRUPT = RED_C
        LABEL_COLOR = GREY_B
        CHAPTER_COLOR = WHITE

        self.camera.background_rgba = [0, 0, 0, 1]
        np.random.seed(42)

        # ════════════════════════════════════════════════════════
        # BEAT 1 — Chapter divider + C6 label (0 → ~2.5 s)
        # ════════════════════════════════════════════════════════

        divider = Line(
            LEFT * 5, RIGHT * 5,
            stroke_color=GREY_B,
            stroke_width=1.5,
        )
        divider.set_opacity(0.4)

        chapter_label = Text("C6", font_size=42, color=CHAPTER_COLOR, weight="BOLD")
        chapter_label.set_backstroke(BLACK, 5)

        chapter_sub = Text("Robustness to Label Corruption", font_size=24, color=GREY_B)
        chapter_sub.set_backstroke(BLACK, 4)
        chapter_sub.next_to(chapter_label, DOWN, buff=0.25)

        self.play(GrowFromCenter(divider), run_time=0.5)
        self.play(
            FadeIn(chapter_label, scale=1.3),
            FadeIn(chapter_sub, shift=UP * 0.15),
            run_time=1.0,
        )
        self.wait(0.5)
        # cumulative ≈ 2.0 s

        self.play(
            FadeOut(divider),
            FadeOut(chapter_sub),
            chapter_label.animate.scale(0.5).to_corner(UL, buff=0.4).set_opacity(0.5),
            run_time=0.8,
        )
        # cumulative ≈ 2.8 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 — 6×6 grid of green cells = clean training data
        #          then corrupt 3 cells red (~2.8 → ~7.0 s)
        # ════════════════════════════════════════════════════════

        GRID_N = 6
        CELL_SIZE = 0.42
        GAP = 0.06

        grid = VGroup()
        cells = []
        for row in range(GRID_N):
            for col in range(GRID_N):
                cell = Square(
                    side_length=CELL_SIZE,
                    fill_color=GREEN_CELL,
                    fill_opacity=0.85,
                    stroke_color=WHITE,
                    stroke_width=1,
                )
                x = (col - (GRID_N - 1) / 2) * (CELL_SIZE + GAP)
                y = ((GRID_N - 1) / 2 - row) * (CELL_SIZE + GAP)
                cell.move_to(np.array([x, y, 0]))
                grid.add(cell)
                cells.append(cell)

        grid.move_to(LEFT * 3.2 + DOWN * 0.1)

        # Staggered wave grow
        self.play(
            LaggedStart(
                *[GrowFromCenter(c) for c in cells],
                lag_ratio=0.03,
            ),
            run_time=1.5,
        )
        # cumulative ≈ 4.3 s

        grid_label = Text("Training Data", font_size=20, color=LABEL_COLOR)
        grid_label.set_backstroke(BLACK, 4)
        grid_label.next_to(grid, UP, buff=0.3)
        self.play(FadeIn(grid_label, shift=DOWN * 0.1), run_time=0.4)
        # cumulative ≈ 4.7 s

        # Corrupt 3 random cells (≈8% of 36)
        corrupt_indices = [5, 14, 27]
        corrupt_cells = [cells[i] for i in corrupt_indices]

        self.play(
            *[
                Succession(
                    Indicate(c, color=RED_CELL, scale_factor=1.3),
                    c.animate.set_fill(RED_CELL, opacity=0.9),
                )
                for c in corrupt_cells
            ],
            run_time=1.2,
        )
        # cumulative ≈ 5.9 s

        frac_label = Text("8%", font_size=24, color=RED_CELL, weight="BOLD")
        frac_label.set_backstroke(BLACK, 4)
        frac_label.next_to(grid, DOWN, buff=0.25)
        corrupt_tag = Text("corrupted", font_size=16, color=GREY_B)
        corrupt_tag.set_backstroke(BLACK, 3)
        corrupt_tag.next_to(frac_label, DOWN, buff=0.1)

        self.play(
            FadeIn(frac_label, shift=UP * 0.1),
            FadeIn(corrupt_tag, shift=UP * 0.05),
            run_time=0.5,
        )
        self.wait(0.3)
        # cumulative ≈ 6.7 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 — Axes + dual validation curves on the right
        #          Clean vs corrupted grokking (~6.7 → ~14.0 s)
        # ════════════════════════════════════════════════════════

        axes = Axes(
            x_range=(0, 3000, 1000),
            y_range=(0, 1.05, 0.2),
            width=7,
            height=4,
            axis_config=dict(
                stroke_color=AXIS_COLOR,
                stroke_width=2,
            ),
        )
        axes.move_to(RIGHT * 2.0 + DOWN * 0.1)

        x_lbl = Text("Steps", font_size=18, color=LABEL_COLOR)
        x_lbl.next_to(axes.x_axis, DOWN, buff=0.25)
        y_lbl = Text("Val. Acc.", font_size=18, color=LABEL_COLOR)
        y_lbl.next_to(axes.y_axis, LEFT, buff=0.25).shift(UP * 0.3)

        self.play(
            FadeIn(axes, shift=UP * 0.15),
            FadeIn(x_lbl, shift=UP * 0.1),
            FadeIn(y_lbl, shift=RIGHT * 0.1),
            run_time=1.0,
        )
        # cumulative ≈ 7.7 s

        # Clean validation curve: late sharp sigmoid (grokking)
        def val_clean(x):
            return 0.05 + 0.90 / (1.0 + np.exp(-0.008 * (x - 1800)))

        # Corrupted validation curve: even later, lower ceiling
        def val_corrupt(x):
            return 0.05 + 0.55 / (1.0 + np.exp(-0.005 * (x - 2400)))

        clean_graph = axes.get_graph(val_clean, x_range=(0, 3000), color=VAL_CLEAN)
        clean_graph.set_stroke(width=3)

        corrupt_graph = axes.get_graph(val_corrupt, x_range=(0, 3000), color=VAL_CORRUPT)
        corrupt_graph.set_stroke(width=3)

        clean_lbl = Text("clean", font_size=18, color=VAL_CLEAN)
        clean_lbl.set_backstroke(BLACK, 4)
        clean_lbl.next_to(axes.c2p(2800, val_clean(2800)), UP, buff=0.15)

        corrupt_lbl = Text("corrupted", font_size=18, color=VAL_CORRUPT)
        corrupt_lbl.set_backstroke(BLACK, 4)
        corrupt_lbl.next_to(axes.c2p(2800, val_corrupt(2800)), DOWN, buff=0.15)

        # Draw clean curve
        self.play(ShowCreation(clean_graph), run_time=2.0)
        self.play(FadeIn(clean_lbl, shift=DOWN * 0.1), run_time=0.4)
        # cumulative ≈ 10.1 s

        # Arrow from grid to chart (data → outcome)
        arrow = Arrow(
            grid.get_right() + RIGHT * 0.15,
            axes.get_left() + LEFT * 0.15,
            stroke_color=GREY_B,
            stroke_width=2,
            buff=0.1,
        )
        arrow.set_opacity(0.5)
        self.play(GrowArrow(arrow), run_time=0.5)
        # cumulative ≈ 10.6 s

        # Draw corrupted curve
        self.play(ShowCreation(corrupt_graph), run_time=2.0)
        self.play(FadeIn(corrupt_lbl, shift=UP * 0.1), run_time=0.4)
        # cumulative ≈ 13.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 4 — Zoom into the gap: narrowed grokking regime
        #          (~13.0 → 16.832 s)
        # ════════════════════════════════════════════════════════

        # Bracket the grokking region between the two curves
        grok_brace = Brace(
            Line(axes.c2p(1600, 0.5), axes.c2p(2600, 0.5)),
            DOWN,
            buff=0.08,
            color=WHITE,
        )
        grok_text = Text("grokking regime", font_size=18, color=WHITE)
        grok_text.set_backstroke(BLACK, 4)
        grok_text.next_to(grok_brace, DOWN, buff=0.1)

        self.play(
            FadeIn(grok_brace, shift=UP * 0.1),
            FadeIn(grok_text, shift=UP * 0.1),
            run_time=0.8,
        )
        # cumulative ≈ 13.8 s

        # Dim the left panel, zoom camera into chart region
        left_panel = VGroup(grid, grid_label, frac_label, corrupt_tag, arrow)

        self.play(
            left_panel.animate.set_opacity(0.2),
            chapter_label.animate.set_opacity(0.15),
            self.frame.animate.scale(0.75).move_to(axes.c2p(2100, 0.5)),
            run_time=2.2,
        )
        # cumulative ≈ 16.0 s

        self.wait(0.832)
        # cumulative ≈ 16.832 s
