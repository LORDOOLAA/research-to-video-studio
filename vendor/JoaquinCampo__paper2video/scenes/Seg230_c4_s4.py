from manimlib import *
import numpy as np


class Seg230_c4_s4(Scene):
    """
    Worked-example: walk through a concrete isomorphism between
    addition mod 5 and multiplication mod 5* Cayley tables, strip
    integer symbols to Greek letters revealing identical structure,
    then overlay empirical learning curves that match.
    Target duration: 26.048 s
    """

    def construct(self):
        # ── color language ──────────────────────────────────────
        ADD_COLOR = BLUE_C
        MUL_COLOR = TEAL_C
        ISO_COLOR = YELLOW
        SYMBOL_COLOR = GREEN_C
        CURVE_A = BLUE_C
        CURVE_B = TEAL_C
        MATCH_COLOR = GREEN_B

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── helpers ─────────────────────────────────────────────
        def make_cayley_table(entries, header_entries, color, label_text):
            """Build a 5x5 Cayley table as VGroup of cells."""
            cell_size = 0.52
            rows, cols = len(entries), len(entries[0])
            total_rows = rows + 1  # header row
            total_cols = cols + 1  # header col
            cells = VGroup()
            texts = VGroup()

            for r in range(total_rows):
                for c in range(total_cols):
                    rect = Square(side_length=cell_size)
                    rect.set_stroke(color, width=1.2)
                    rect.move_to(np.array([
                        c * cell_size, -r * cell_size, 0
                    ]))
                    if r == 0 or c == 0:
                        rect.set_fill(color, opacity=0.12)
                    else:
                        rect.set_fill(BLACK, opacity=0.6)
                    cells.add(rect)

                    # text content
                    if r == 0 and c == 0:
                        txt = Text(label_text, font_size=13, color=color)
                    elif r == 0 and c > 0:
                        txt = Text(str(header_entries[c - 1]), font_size=14, color=color)
                    elif c == 0 and r > 0:
                        txt = Text(str(header_entries[r - 1]), font_size=14, color=color)
                    else:
                        txt = Text(str(entries[r - 1][c - 1]), font_size=14, color=WHITE)
                    txt.set_backstroke(BLACK, 3)
                    txt.move_to(rect)
                    texts.add(txt)

            table = VGroup(cells, texts)
            table.move_to(ORIGIN)
            return table, cells, texts

        # ── Addition mod 5 table ────────────────────────────────
        add_headers = [0, 1, 2, 3, 4]
        add_entries = [
            [(i + j) % 5 for j in range(5)]
            for i in range(5)
        ]
        add_table, add_cells, add_texts = make_cayley_table(
            add_entries, add_headers, ADD_COLOR, "+"
        )
        add_title = Text("+ mod 5", font_size=24, color=ADD_COLOR)
        add_title.set_backstroke(BLACK, 4)
        add_table.shift(LEFT * 3.5 + UP * 0.6)
        add_title.next_to(add_table, UP, buff=0.25)

        # ── Multiplication mod 5 (on nonzero elements) ──────────
        # Mult mod 5 on {1,2,3,4} — the multiplicative group
        mul_headers = [1, 2, 3, 4]
        mul_entries = [
            [(i * j) % 5 for j in mul_headers]
            for i in mul_headers
        ]
        mul_table_raw, mul_cells, mul_texts = make_cayley_table(
            mul_entries, mul_headers, MUL_COLOR, "×"
        )
        mul_title = Text("× mod 5", font_size=24, color=MUL_COLOR)
        mul_title.set_backstroke(BLACK, 4)

        # Rebuild mul table as 4x4 (already 4x4 from entries)
        mul_table_raw.shift(RIGHT * 3.0 + UP * 0.6)
        mul_title.next_to(mul_table_raw, UP, buff=0.25)

        # ── Beat 1: FadeIn both Cayley tables (~4.5 s) ──────────
        self.play(
            FadeIn(add_table, shift=UP * 0.3),
            FadeIn(add_title, shift=DOWN * 0.1),
            run_time=1.5,
        )
        self.play(
            FadeIn(mul_table_raw, shift=UP * 0.3),
            FadeIn(mul_title, shift=DOWN * 0.1),
            run_time=1.5,
        )
        self.wait(1.5)
        # cumulative ≈ 4.5 s

        # ── Beat 2: Strip symbols — replace integers with Greek ──
        # The isomorphism: 0↔1, 1↔2, 2↔4, 3↔3, 4↔1 is not the point
        # We show: integers → Greek symbols to show "structure is the same"
        greek_map = {0: "α", 1: "β", 2: "γ", 3: "δ", 4: "ε"}
        mul_greek_map = {1: "β", 2: "γ", 3: "δ", 4: "ε"}

        # Create Greek-letter versions of add table texts
        add_greek_texts = VGroup()
        idx = 0
        add_rows, add_cols = 5, 5
        for r in range(add_rows + 1):
            for c in range(add_cols + 1):
                cell_rect = add_cells[idx]
                if r == 0 and c == 0:
                    txt = Text("+", font_size=13, color=SYMBOL_COLOR)
                elif r == 0 and c > 0:
                    txt = Text(greek_map[add_headers[c - 1]], font_size=14, color=SYMBOL_COLOR)
                elif c == 0 and r > 0:
                    txt = Text(greek_map[add_headers[r - 1]], font_size=14, color=SYMBOL_COLOR)
                else:
                    val = add_entries[r - 1][c - 1] if r > 0 and c > 0 else 0
                    txt = Text(greek_map[val], font_size=14, color=SYMBOL_COLOR)
                txt.set_backstroke(BLACK, 3)
                txt.move_to(cell_rect)
                add_greek_texts.add(txt)
                idx += 1

        # Create Greek-letter versions of mul table texts
        mul_greek_texts = VGroup()
        idx = 0
        mul_rows, mul_cols = 4, 4
        for r in range(mul_rows + 1):
            for c in range(mul_cols + 1):
                cell_rect = mul_cells[idx]
                if r == 0 and c == 0:
                    txt = Text("×", font_size=13, color=SYMBOL_COLOR)
                elif r == 0 and c > 0:
                    txt = Text(mul_greek_map[mul_headers[c - 1]], font_size=14, color=SYMBOL_COLOR)
                elif c == 0 and r > 0:
                    txt = Text(mul_greek_map[mul_headers[r - 1]], font_size=14, color=SYMBOL_COLOR)
                else:
                    val = mul_entries[r - 1][c - 1] if r > 0 and c > 0 else 1
                    txt = Text(mul_greek_map[val], font_size=14, color=SYMBOL_COLOR)
                txt.set_backstroke(BLACK, 3)
                txt.move_to(cell_rect)
                mul_greek_texts.add(txt)
                idx += 1

        # Simultaneous symbol replacement
        self.play(
            FadeTransform(add_texts, add_greek_texts),
            FadeTransform(mul_texts, mul_greek_texts),
            run_time=2.5,
        )

        # Flash all cells to highlight identical structure
        iso_label = Text(
            "identical structure", font_size=26, color=ISO_COLOR,
        )
        iso_label.set_backstroke(BLACK, 4)
        iso_label.move_to(UP * 3.0)

        self.play(
            FadeIn(iso_label, shift=DOWN * 0.15),
            run_time=0.8,
        )
        self.wait(1.5)
        # cumulative ≈ 9.3 s

        # ── Beat 3: Bijection arrows between tables ──────────────
        # Draw curved arrows from left table cells → right table cells
        arrows = VGroup()
        # Connect corresponding header elements as a visual shorthand
        # add headers: 0,1,2,3,4 → positions in add table
        # Show 4 arrows: β↔β, γ↔γ, δ↔δ, ε↔ε
        add_header_cells = [add_cells[i] for i in [2, 3, 4, 5]]  # cols 1-4 of row 0
        mul_header_cells = [mul_cells[i] for i in [1, 2, 3, 4]]  # cols 1-4 of row 0

        for ac, mc in zip(add_header_cells, mul_header_cells):
            arrow = CurvedArrow(
                ac.get_right() + RIGHT * 0.05,
                mc.get_left() + LEFT * 0.05,
                angle=-TAU / 6,
                color=ISO_COLOR,
                stroke_width=2,
                tip_width_ratio=4,
            )
            arrows.add(arrow)

        self.play(
            *[GrowArrow(a) for a in arrows],
            run_time=2.0,
        )
        self.wait(1.5)
        # cumulative ≈ 12.8 s

        # ── Beat 4: Shrink tables up, bring in learning curves ───
        top_group = VGroup(
            add_table, add_title, add_greek_texts,
            mul_table_raw, mul_title, mul_greek_texts,
            arrows, iso_label,
        )

        self.play(
            top_group.animate.scale(0.55).move_to(UP * 2.5),
            run_time=1.5,
        )
        # cumulative ≈ 14.3 s

        # ── Build overlapping learning curves ────────────────────
        axes = Axes(
            x_range=(0, 100, 20),
            y_range=(0, 1.05, 0.2),
            width=9,
            height=3.2,
            axis_config=dict(
                stroke_color=GREY_B,
                stroke_width=1.5,
            ),
        )
        axes.shift(DOWN * 1.3)

        x_lab = Text("epoch", font_size=18, color=GREY_B)
        x_lab.set_backstroke(BLACK, 3)
        x_lab.next_to(axes.x_axis, DOWN, buff=0.2)
        y_lab = Text("accuracy", font_size=18, color=GREY_B)
        y_lab.set_backstroke(BLACK, 3)
        y_lab.next_to(axes.y_axis, LEFT, buff=0.2).shift(UP * 0.3)

        # Curve A: addition mod 5 learning
        def curve_a(x):
            return 1.0 / (1.0 + np.exp(-0.12 * (x - 55)))

        # Curve B: multiplication mod 5 learning (nearly identical)
        def curve_b(x):
            return 1.0 / (1.0 + np.exp(-0.11 * (x - 57)))

        graph_a = axes.get_graph(curve_a, x_range=(0, 100), color=CURVE_A)
        graph_a.set_stroke(width=3)
        graph_b = axes.get_graph(curve_b, x_range=(0, 100), color=CURVE_B)
        graph_b.set_stroke(width=3, opacity=0.85)

        label_a = Text("+ mod 5", font_size=18, color=CURVE_A)
        label_a.set_backstroke(BLACK, 3)
        label_a.next_to(axes.c2p(100, curve_a(100)), RIGHT, buff=0.12)
        label_b = Text("× mod 5", font_size=18, color=CURVE_B)
        label_b.set_backstroke(BLACK, 3)
        label_b.next_to(axes.c2p(100, curve_b(100)), RIGHT, buff=0.12).shift(DOWN * 0.25)

        self.play(
            FadeIn(axes, shift=UP * 0.2),
            FadeIn(x_lab), FadeIn(y_lab),
            run_time=1.2,
        )
        self.play(
            ShowCreation(graph_a),
            run_time=2.0,
        )
        self.play(FadeIn(label_a, shift=LEFT * 0.1), run_time=0.5)
        self.play(
            ShowCreation(graph_b),
            run_time=2.0,
        )
        self.play(FadeIn(label_b, shift=LEFT * 0.1), run_time=0.5)
        # cumulative ≈ 20.5 s

        # ── Beat 5: Highlight overlap — curves match ─────────────
        # Flash both curves simultaneously
        overlap_rect = SurroundingRectangle(
            VGroup(graph_a, graph_b),
            color=MATCH_COLOR,
            stroke_width=2,
            buff=0.15,
        )

        match_label = Text(
            "isomorphic tasks → same learning dynamics",
            font_size=22, color=MATCH_COLOR,
        )
        match_label.set_backstroke(BLACK, 4)
        match_label.next_to(axes, DOWN, buff=0.5)

        self.play(
            ShowCreation(overlap_rect),
            FadeIn(match_label, shift=UP * 0.15),
            run_time=1.8,
        )
        self.wait(1.5)
        # cumulative ≈ 23.8 s

        # ── Closing: gentle zoom toward the overlap ──────────────
        self.play(
            self.frame.animate.scale(0.9).move_to(
                axes.c2p(60, 0.5) + UP * 0.5
            ),
            run_time=2.248,
        )
        # cumulative ≈ 26.048 s
