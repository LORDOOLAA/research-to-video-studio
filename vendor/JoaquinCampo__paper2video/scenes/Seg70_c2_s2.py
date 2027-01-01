from manimlib import *
import numpy as np


class Seg70_c2_s2(Scene):
    """
    Mechanism-flow: strip semantic cues from data table to reveal
    pure relational structure, then zoom into microscope-lens metaphor.
    Target duration: 19.051 s
    """

    def construct(self):
        # ── colour palette ──────────────────────────────────────
        CELL_FILL = "#1E293B"
        CELL_BORDER = "#475569"
        HIDDEN_MASK = "#334155"
        LABEL_COL = "#94A3B8"
        STRIP_RED = "#EF4444"
        DOT_TEAL = "#2DD4BF"
        DOT_AMBER = "#F59E0B"
        LENS_RING = "#60A5FA"
        STRUCT_BLUE = "#3B82F6"

        N = 8  # table dimension
        cell_size = 0.55
        np.random.seed(70)

        # ════════════════════════════════════════════════════════
        # BEAT 1 – 8×8 multiplication table with grey mask (inherited)
        # ≈ 4.0 s
        # ════════════════════════════════════════════════════════

        # Build the 8×8 grid
        cells = VGroup()
        cell_texts = VGroup()
        for r in range(N):
            for c in range(N):
                rect = Square(side_length=cell_size)
                rect.set_stroke(CELL_BORDER, width=1.2)
                rect.set_fill(CELL_FILL, opacity=0.9)
                rect.move_to(np.array([
                    (c - N / 2 + 0.5) * cell_size,
                    (N / 2 - 0.5 - r) * cell_size,
                    0,
                ]))
                cells.add(rect)

                val = ((r + 1) * (c + 1)) % 11  # mod-11 table
                txt = Text(str(val), font_size=14, color=WHITE)
                txt.move_to(rect.get_center())
                cell_texts.add(txt)

        table = VGroup(cells, cell_texts)
        table.move_to(ORIGIN)

        # Mask: hide ~30% of cells (unseen entries)
        mask_indices = np.random.choice(N * N, size=int(N * N * 0.3), replace=False)
        masks = VGroup()
        for idx in mask_indices:
            mask = cells[idx].copy()
            mask.set_fill(HIDDEN_MASK, opacity=0.95)
            mask.set_stroke(HIDDEN_MASK, width=1.2)
            masks.add(mask)

        self.play(FadeIn(table, shift=UP * 0.2), run_time=1.2)
        self.play(FadeIn(masks, lag_ratio=0.05), run_time=0.8)
        # cumulative ≈ 2.0 s

        # Pulse hidden cells
        self.play(
            masks.animate.set_fill(opacity=0.6),
            run_time=0.5,
            rate_func=there_and_back,
        )
        self.wait(0.3)
        # cumulative ≈ 2.8 s

        # Row / column header labels (semantic: "cat", "7", etc.)
        sem_labels_text = ["cat", "7", "sun", "π", "red", "∂", "egg", "Ω"]
        row_labels = VGroup()
        col_labels = VGroup()
        for i in range(N):
            rl = Text(sem_labels_text[i], font_size=13, color=LABEL_COL)
            rl.next_to(cells[i * N], LEFT, buff=0.12)
            row_labels.add(rl)
            cl = Text(sem_labels_text[i], font_size=13, color=LABEL_COL)
            cl.next_to(cells[i], UP, buff=0.12)
            col_labels.add(cl)

        self.play(
            FadeIn(row_labels, shift=RIGHT * 0.05),
            FadeIn(col_labels, shift=DOWN * 0.05),
            run_time=0.7,
        )
        self.wait(0.5)
        # cumulative ≈ 4.0 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 – Flanking cue columns slide in, then get stripped
        # ≈ 6.5 s
        # ════════════════════════════════════════════════════════

        table_right = table.get_right()[0] + 0.9

        # Three cue columns: token-identity, texture swatches, language priors
        cue_col_x = [table_right + 0.7, table_right + 1.8, table_right + 2.9]
        cue_headers = ["Token IDs", "Textures", "Priors"]
        cue_colors = ["#A78BFA", "#F97316", "#22D3EE"]

        cue_groups = VGroup()
        for ci, (cx, header, col) in enumerate(zip(cue_col_x, cue_headers, cue_colors)):
            grp = VGroup()
            hdr = Text(header, font_size=16, color=col, weight="BOLD")
            hdr.move_to(np.array([cx, table.get_top()[1] + 0.35, 0]))
            grp.add(hdr)
            for row in range(N):
                if ci == 0:
                    item = Text(sem_labels_text[row], font_size=13, color=col)
                elif ci == 1:
                    item = Square(side_length=0.3)
                    item.set_fill(col, opacity=0.6)
                    item.set_stroke(col, width=1)
                else:
                    item = Text("💬", font_size=14)
                item.move_to(np.array([
                    cx,
                    (N / 2 - 0.5 - row) * cell_size,
                    0,
                ]))
                grp.add(item)
            cue_groups.add(grp)

        # Slide in from the right
        for grp in cue_groups:
            grp.shift(RIGHT * 3)

        self.play(
            LaggedStart(
                *[grp.animate.shift(LEFT * 3) for grp in cue_groups],
                lag_ratio=0.25,
            ),
            run_time=1.8,
        )
        self.wait(0.5)
        # cumulative ≈ 6.3 s

        # Red cross-out lines over each cue column
        crosses = VGroup()
        for grp in cue_groups:
            bbox = SurroundingRectangle(grp, buff=0.08, color=STRIP_RED, stroke_width=2)
            line1 = Line(bbox.get_corner(UL), bbox.get_corner(DR), color=STRIP_RED, stroke_width=3)
            line2 = Line(bbox.get_corner(UR), bbox.get_corner(DL), color=STRIP_RED, stroke_width=3)
            crosses.add(VGroup(bbox, line1, line2))

        self.play(
            LaggedStart(
                *[ShowCreation(cr) for cr in crosses],
                lag_ratio=0.2,
            ),
            run_time=1.5,
        )
        # cumulative ≈ 7.8 s

        # Fade out cue columns and crosses
        self.play(
            FadeOut(VGroup(cue_groups, crosses), shift=RIGHT * 1.5),
            run_time=1.0,
        )
        # cumulative ≈ 8.8 s

        # Strip the row/column text labels too
        self.play(
            FadeOut(row_labels, shift=LEFT * 0.3),
            FadeOut(col_labels, shift=UP * 0.3),
            run_time=0.7,
        )
        self.wait(0.5)
        # cumulative ≈ 10.0 s → only raw table remains (no semantic cues)

        # ════════════════════════════════════════════════════════
        # BEAT 3 – Cell contents morph into uniform dots, borders fade
        # ≈ 5.0 s
        # ════════════════════════════════════════════════════════

        # Each cell text → colored dot
        dots = VGroup()
        for i, txt in enumerate(cell_texts):
            dot = Dot(radius=0.08, color=DOT_TEAL)
            dot.move_to(txt.get_center())
            dots.add(dot)

        # Masked cells get amber dots
        for idx in mask_indices:
            dots[idx].set_color(DOT_AMBER)

        self.play(
            FadeOut(masks),
            LaggedStart(
                *[FadeTransform(txt, dot) for txt, dot in zip(cell_texts, dots)],
                lag_ratio=0.01,
            ),
            run_time=1.8,
        )
        # cumulative ≈ 11.8 s

        # Fade cell borders to thin grey, then to nothing
        self.play(
            cells.animate.set_stroke(GREY_E, width=0.5).set_fill(opacity=0.0),
            run_time=1.2,
        )
        self.play(
            FadeOut(cells),
            run_time=0.8,
        )
        # cumulative ≈ 13.8 s

        # Draw faint relational lines between neighboring dots (grid adjacency)
        rel_lines = VGroup()
        for r in range(N):
            for c in range(N):
                idx = r * N + c
                if c < N - 1:
                    nidx = r * N + c + 1
                    line = Line(
                        dots[idx].get_center(), dots[nidx].get_center(),
                        stroke_color=STRUCT_BLUE, stroke_width=0.8, stroke_opacity=0.4,
                    )
                    rel_lines.add(line)
                if r < N - 1:
                    nidx = (r + 1) * N + c
                    line = Line(
                        dots[idx].get_center(), dots[nidx].get_center(),
                        stroke_color=STRUCT_BLUE, stroke_width=0.8, stroke_opacity=0.4,
                    )
                    rel_lines.add(line)

        self.play(
            ShowCreation(rel_lines, lag_ratio=0.01),
            run_time=1.0,
        )
        self.wait(0.2)
        # cumulative ≈ 15.0 s → pure relational structure visible

        # ════════════════════════════════════════════════════════
        # BEAT 4 – Microscope-lens zoom metaphor
        # ≈ 4.051 s
        # ════════════════════════════════════════════════════════

        # Draw a circular lens ring around the dot grid
        dot_group = VGroup(dots, rel_lines)

        lens_outer = Circle(radius=2.8, color=LENS_RING, stroke_width=3)
        lens_outer.move_to(dot_group.get_center())
        lens_inner = Circle(radius=2.5, color=LENS_RING, stroke_width=1.5, stroke_opacity=0.4)
        lens_inner.move_to(dot_group.get_center())

        lens_label = Text("analytical lens", font_size=22, color=LENS_RING, weight="BOLD")
        lens_label.set_backstroke(BLACK, 4)
        lens_label.next_to(lens_outer, DOWN, buff=0.25)

        self.play(
            ShowCreation(lens_outer),
            ShowCreation(lens_inner),
            run_time=1.2,
        )
        self.play(
            FadeIn(lens_label, shift=UP * 0.1),
            run_time=0.6,
        )
        # cumulative ≈ 16.8 s

        # Zoom camera in toward the structure through the lens
        self.play(
            self.frame.animate.scale(0.65).move_to(dot_group.get_center()),
            dot_group.animate.set_opacity(1.0),
            lens_outer.animate.set_stroke(opacity=0.6),
            lens_inner.animate.set_stroke(opacity=0.2),
            run_time=2.0,
        )
        # cumulative ≈ 18.8 s

        self.wait(0.251)
        # cumulative ≈ 19.051 s
