from manimlib import *
import numpy as np


class Seg290_c5_s1(Scene):
    """
    Results-plot: weight decay as dominant regulariser for data efficiency.
    Paired generalization curves with regime bands and quantitative bracket,
    built on top of an inherited ablation grid.
    Target duration: 17.941 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        GREEN_WD = "#2ECC71"
        GRAY_BASE = "#95A5A6"
        GOLD = "#FFD700"
        BAND_LO = "#E74C3C"
        BAND_HI = "#27AE60"
        TEAL = "#2EC4B6"

        # ════════════════════════════════════════════════════════
        # BEAT 1 – Ablation grid with WD column highlight
        # ≈ 5.0 s                                 cumul = 5.0 s
        # ════════════════════════════════════════════════════════

        col_names = ["WD", "Dropout", "Noise", "LR sched", "Batch"]
        col_colors = [GREEN_WD, GRAY_BASE, GRAY_BASE, GRAY_BASE, GRAY_BASE]
        n_cols = len(col_names)
        n_rows = 3
        cell_w, cell_h = 1.5, 0.55
        grid_w = n_cols * cell_w
        grid_h = (n_rows + 1) * cell_h  # +1 for header

        grid = VGroup()
        headers = VGroup()
        cells = VGroup()

        x0 = -grid_w / 2 + cell_w / 2
        y0 = grid_h / 2 - cell_h / 2

        # Header row
        for c in range(n_cols):
            hdr = Text(col_names[c], font_size=18, color=col_colors[c], weight="BOLD")
            hdr.move_to(np.array([x0 + c * cell_w, y0, 0]))
            headers.add(hdr)

        # Data rows (checkmarks / dashes)
        np.random.seed(7)
        for r in range(n_rows):
            for c in range(n_cols):
                val = "✓" if np.random.random() > 0.4 else "–"
                clr = col_colors[c] if val == "✓" else GREY_C
                cell = Text(val, font_size=20, color=clr)
                cell.move_to(np.array([x0 + c * cell_w, y0 - (r + 1) * cell_h, 0]))
                cells.add(cell)

        grid.add(headers, cells)
        grid.move_to(UP * 0.5)

        # Grid title
        grid_title = Text("Ablation Study", font_size=28, color=WHITE)
        grid_title.next_to(grid, UP, buff=0.35)

        self.play(
            FadeIn(grid, shift=UP * 0.2),
            FadeIn(grid_title, shift=DOWN * 0.1),
            run_time=1.4,
        )
        # cumul ≈ 1.4 s

        # Highlight rectangle over WD column
        wd_highlight = Rectangle(
            width=cell_w + 0.2,
            height=grid_h + 0.15,
            stroke_color=GREEN_WD,
            stroke_width=3.5,
            fill_color=GREEN_WD,
            fill_opacity=0.08,
        )
        wd_highlight.move_to(np.array([x0, grid.get_center()[1], 0]))

        self.play(FadeIn(wd_highlight), run_time=0.8)
        # cumul ≈ 2.2 s

        # Fade out non-WD columns
        non_wd_headers = VGroup(*[headers[i] for i in range(1, n_cols)])
        non_wd_cells = VGroup(*[cells[i] for i in range(len(cells)) if i % n_cols != 0])

        self.play(
            FadeOut(non_wd_headers, shift=DOWN * 0.15),
            FadeOut(non_wd_cells, shift=DOWN * 0.15),
            FadeOut(grid_title),
            run_time=0.8,
        )
        # cumul ≈ 3.0 s

        # Shrink remaining WD column + highlight to top-left
        wd_remnant = VGroup(
            headers[0],
            *[cells[i] for i in range(len(cells)) if i % n_cols == 0],
            wd_highlight,
        )
        self.play(
            wd_remnant.animate.scale(0.5).to_corner(UL, buff=0.35),
            run_time=1.0,
        )
        # cumul ≈ 4.0 s

        self.wait(0.4)
        # cumul ≈ 4.4 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Axes emerge; generalization curves
        # ≈ 7.5 s                                 cumul = 11.9 s
        # ════════════════════════════════════════════════════════

        axes = Axes(
            x_range=(0, 1.05, 0.2),
            y_range=(0, 105, 20),
            width=9.0,
            height=4.8,
            axis_config={
                "include_ticks": True,
                "include_tip": True,
                "stroke_width": 2,
            },
        )
        axes.shift(DOWN * 0.35 + RIGHT * 0.3)

        x_label = Text("Data fraction", font_size=22)
        x_label.next_to(axes.x_axis, DOWN, buff=0.25)
        y_label = Text("Gen. accuracy (%)", font_size=22)
        y_label.rotate(PI / 2)
        y_label.next_to(axes.y_axis, LEFT, buff=0.3)

        # Grow axes from the WD column center
        wd_center = wd_remnant.get_center()
        self.play(
            GrowFromPoint(axes, wd_center),
            FadeIn(x_label, shift=UP * 0.1),
            FadeIn(y_label, shift=RIGHT * 0.1),
            run_time=1.8,
        )
        # cumul ≈ 6.2 s

        # Baseline curve (no WD): slow rise, plateaus around 60%
        def baseline_fn(x):
            return 15 + 45 / (1 + np.exp(-8 * (x - 0.65)))

        # WD curve: earlier rise, reaches ~90%
        def wd_fn(x):
            return 10 + 82 / (1 + np.exp(-10 * (x - 0.35)))

        xs = np.linspace(0.02, 1.0, 100)

        baseline_curve = VMobject(stroke_color=GRAY_BASE, stroke_width=4)
        baseline_curve.set_points_smoothly([axes.c2p(x, baseline_fn(x)) for x in xs])

        wd_curve = VMobject(stroke_color=GREEN_WD, stroke_width=5)
        wd_curve.set_points_smoothly([axes.c2p(x, wd_fn(x)) for x in xs])

        baseline_lbl = Text("baseline", font_size=20, color=GRAY_BASE)
        baseline_lbl.next_to(axes.c2p(0.95, baseline_fn(0.95)), UP, buff=0.15)
        wd_lbl = Text("+ weight decay", font_size=20, color=GREEN_WD, weight="BOLD")
        wd_lbl.next_to(axes.c2p(0.75, wd_fn(0.75)), UP, buff=0.2)

        # Trace baseline first
        self.play(ShowCreation(baseline_curve), run_time=1.8)
        self.play(FadeIn(baseline_lbl, shift=DOWN * 0.08), run_time=0.4)
        # cumul ≈ 8.4 s

        # Trace WD curve
        self.play(ShowCreation(wd_curve), run_time=1.8)
        self.play(FadeIn(wd_lbl, shift=DOWN * 0.08), run_time=0.4)
        # cumul ≈ 10.6 s

        self.wait(0.4)
        # cumul ≈ 11.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Regime bands + quantitative bracket
        # ≈ 6.941 s                              cumul = 17.941 s
        # ════════════════════════════════════════════════════════

        # Narrow regime band (baseline needs >0.55 data fraction)
        narrow_band = Polygon(
            axes.c2p(0.55, 0), axes.c2p(1.0, 0),
            axes.c2p(1.0, 105), axes.c2p(0.55, 105),
            fill_color=BAND_LO, fill_opacity=0.1,
            stroke_width=0,
        )
        narrow_lbl = Text("baseline regime", font_size=18, color=BAND_LO)
        narrow_lbl.move_to(axes.c2p(0.775, 10))

        # Wide regime band (WD needs only ~0.25)
        wide_band = Polygon(
            axes.c2p(0.25, 0), axes.c2p(1.0, 0),
            axes.c2p(1.0, 105), axes.c2p(0.25, 105),
            fill_color=BAND_HI, fill_opacity=0.08,
            stroke_width=0,
        )
        wide_lbl = Text("WD regime", font_size=18, color=BAND_HI)
        wide_lbl.move_to(axes.c2p(0.35, 10))

        self.play(
            GrowFromEdge(wide_band, LEFT),
            FadeIn(wide_lbl, shift=UP * 0.08),
            run_time=1.2,
        )
        self.play(
            GrowFromEdge(narrow_band, LEFT),
            FadeIn(narrow_lbl, shift=UP * 0.08),
            run_time=1.0,
        )
        # cumul ≈ 13.2 s

        # Quantitative bracket: data fraction saved
        # WD reaches 70% acc at x≈0.30, baseline at x≈0.65 → >50% less data
        thresh_y = 70
        wd_x_at_thresh = 0.30
        base_x_at_thresh = 0.65

        thresh_line = DashedLine(
            axes.c2p(0, thresh_y), axes.c2p(1.0, thresh_y),
            dash_length=0.08, color=GOLD, stroke_width=1.5,
        )
        thresh_label = Text("70% acc", font_size=18, color=GOLD)
        thresh_label.next_to(axes.c2p(0.03, thresh_y), UP, buff=0.08)

        self.play(
            ShowCreation(thresh_line),
            FadeIn(thresh_label, shift=DOWN * 0.05),
            run_time=0.8,
        )
        # cumul ≈ 14.0 s

        # Bracket between the two x-intercepts at threshold
        p_wd = axes.c2p(wd_x_at_thresh, thresh_y)
        p_base = axes.c2p(base_x_at_thresh, thresh_y)
        dot_wd = Dot(p_wd, radius=0.06, color=GREEN_WD)
        dot_base = Dot(p_base, radius=0.06, color=GRAY_BASE)

        bracket_y = axes.c2p(0, thresh_y - 12)[1]
        tick_h = 0.12
        bk_left = np.array([p_wd[0], bracket_y, 0])
        bk_right = np.array([p_base[0], bracket_y, 0])
        bk_main = Line(bk_left, bk_right, color=GOLD, stroke_width=4)
        bk_t1 = Line(bk_left + UP * tick_h, bk_left + DOWN * tick_h, color=GOLD, stroke_width=4)
        bk_t2 = Line(bk_right + UP * tick_h, bk_right + DOWN * tick_h, color=GOLD, stroke_width=4)
        bracket = VGroup(bk_main, bk_t1, bk_t2)

        bracket_text = Text(">50% less data", font_size=24, color=GOLD, weight="BOLD")
        bracket_text.set_backstroke(BLACK, 4)
        bracket_text.next_to(bk_main, DOWN, buff=0.15)

        self.play(
            FadeIn(dot_wd, scale=1.3),
            FadeIn(dot_base, scale=1.3),
            run_time=0.6,
        )
        self.play(
            DrawBorderThenFill(bracket),
            FadeIn(bracket_text, shift=UP * 0.08),
            run_time=1.5,
        )
        # cumul ≈ 16.1 s

        # Pulse the WD curve to emphasise dominance
        self.play(
            wd_curve.animate.set_stroke(width=8),
            run_time=0.5,
        )
        self.play(
            wd_curve.animate.set_stroke(width=5),
            run_time=0.5,
        )
        # cumul ≈ 17.1 s

        self.wait(0.841)
        # cumul ≈ 17.941 s  ✓
