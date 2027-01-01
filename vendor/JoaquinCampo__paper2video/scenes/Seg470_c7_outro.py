from manimlib import *
import numpy as np


class Seg470_c7_outro(Scene):
    """
    Chapter 7 outro – synthesis-board: compress grokking arc into timeline
    strip, then resolve into fitting-vs-understanding inequality.
    Target duration: 20.352 s
    """

    def construct(self):
        # ── colour language ───────────────────────────────────────
        KNOWN_BLUE = "#4FC3F7"
        UNKNOWN_GREY = "#90A4AE"
        EVIDENCE_GREEN = "#66BB6A"
        MYTH_RED = "#EF5350"
        INTERP_PURPLE = "#AB47BC"
        MEM_RED = "#E57373"
        PLAT_AMBER = "#FFD54F"
        GEN_GREEN = "#81C784"
        GHOST_OP = 0.30

        self.camera.background_rgba = [0, 0, 0, 1]

        # ══════════════════════════════════════════════════════════
        # BEAT 1  Inherited frontier layout → compress leftward
        # 0 → ~3.5 s
        # ══════════════════════════════════════════════════════════

        # Reconstruct a simplified frontier-map tableau as continuity anchor
        divider = DashedLine(
            UP * 2.8, DOWN * 2.8,
            dash_length=0.12, color=GREY_C, stroke_width=1.5,
        )
        known_header = Text("KNOWN", font_size=24, color=KNOWN_BLUE, weight="BOLD")
        known_header.set_backstroke(BLACK, 4)
        known_header.move_to(UP * 2.4 + LEFT * 3.2)

        unknown_header = Text("OPEN", font_size=24, color=UNKNOWN_GREY, weight="BOLD")
        unknown_header.set_backstroke(BLACK, 4)
        unknown_header.set_opacity(0.55)
        unknown_header.move_to(UP * 2.4 + RIGHT * 3.2)

        # Mini evidence tiles (left column)
        tile_labels = ["delays", "structure", "controls"]
        tiles = VGroup()
        for i, lbl in enumerate(tile_labels):
            box = RoundedRectangle(
                width=2.2, height=0.7, corner_radius=0.06,
                fill_color="#1A2636", fill_opacity=0.85,
                stroke_color=KNOWN_BLUE, stroke_width=1.5,
            )
            txt = Text(lbl, font_size=14, color=WHITE)
            txt.move_to(box.get_center())
            tile = VGroup(box, txt)
            tile.move_to(LEFT * 3.2 + UP * (0.6 - i * 1.0))
            tiles.add(tile)

        # Ghost network (right column)
        net_dots = VGroup()
        for li in range(3):
            for ni in range(3):
                d = Circle(
                    radius=0.08, stroke_color=UNKNOWN_GREY,
                    stroke_width=1, stroke_opacity=GHOST_OP,
                    fill_color=UNKNOWN_GREY, fill_opacity=GHOST_OP * 0.3,
                )
                d.move_to(np.array([
                    3.0 + (li - 1) * 0.7,
                    0.0 + (ni - 1) * 0.55,
                    0,
                ]))
                net_dots.add(d)

        frontier = VGroup(divider, known_header, unknown_header, tiles, net_dots)
        self.add(frontier)
        self.wait(0.3)

        # Slide everything left and shrink 60 %
        self.play(
            frontier.animate.scale(0.4).move_to(LEFT * 5.5 + UP * 1.0),
            run_time=1.8,
            rate_func=smooth,
        )
        self.play(FadeOut(frontier), run_time=0.8)
        # cumulative ≈ 2.9 s

        # ══════════════════════════════════════════════════════════
        # BEAT 2  Draw three-phase timeline strip
        # 2.9 → ~9.0 s
        # ══════════════════════════════════════════════════════════

        strip_y = UP * 0.5
        strip_width = 10.0
        strip_height = 1.2
        phase_widths = [3.5, 3.0, 3.5]  # memorization, plateau, generalization
        phase_colors = [MEM_RED, PLAT_AMBER, GEN_GREEN]
        phase_labels = ["Memorization", "Plateau", "Generalization"]
        phase_opacities = [0.65, 0.50, 0.70]

        x_left = -strip_width / 2

        bands = VGroup()
        labels = VGroup()
        x_cursor = x_left
        for pw, pc, pl, po in zip(phase_widths, phase_colors, phase_labels, phase_opacities):
            band = Rectangle(
                width=pw, height=strip_height,
                fill_color=pc, fill_opacity=po,
                stroke_color=pc, stroke_width=1.5,
            )
            band.move_to(np.array([x_cursor + pw / 2, strip_y[1], 0]))
            bands.add(band)

            lbl = Text(pl, font_size=18, color=WHITE, weight="BOLD")
            lbl.set_backstroke(BLACK, 4)
            lbl.move_to(band.get_center())
            labels.add(lbl)

            x_cursor += pw

        # Animate bands left-to-right
        for band, lbl in zip(bands, labels):
            band.save_state()
            band.stretch(0, 0, about_edge=LEFT)
            band.set_opacity(0)

        self.play(
            bands[0].animate.restore(),
            run_time=1.2,
        )
        self.play(FadeIn(labels[0], scale=0.8), run_time=0.5)

        self.play(
            bands[1].animate.restore(),
            run_time=1.0,
        )
        self.play(FadeIn(labels[1], scale=0.8), run_time=0.5)

        self.play(
            bands[2].animate.restore(),
            run_time=1.2,
        )
        self.play(FadeIn(labels[2], scale=0.8), run_time=0.5)

        # Thin arrow underneath
        timeline_arrow = Arrow(
            LEFT * (strip_width / 2 + 0.3) + DOWN * 0.6 + strip_y,
            RIGHT * (strip_width / 2 + 0.3) + DOWN * 0.6 + strip_y,
            stroke_color=GREY_B, stroke_width=2, buff=0,
            max_tip_length_to_length_ratio=0.04,
        )
        epoch_label = Text("training epochs →", font_size=14, color=GREY_B)
        epoch_label.next_to(timeline_arrow, DOWN, buff=0.12)

        self.play(
            GrowArrow(timeline_arrow),
            FadeIn(epoch_label),
            run_time=0.8,
        )
        self.wait(0.3)
        # cumulative ≈ 8.9 s

        # ══════════════════════════════════════════════════════════
        # BEAT 3  Icons above bands: lookup table → hourglass → circuit
        # 8.9 → ~13.0 s
        # ══════════════════════════════════════════════════════════

        # Lookup table icon above Memorization band
        lut_icon = self._make_lut_icon(MEM_RED)
        lut_icon.set_height(0.9)
        lut_icon.next_to(bands[0], UP, buff=0.3)

        self.play(GrowFromCenter(lut_icon), run_time=0.9)

        # Hourglass icon above Plateau band
        hg_icon = self._make_hourglass_icon(PLAT_AMBER)
        hg_icon.set_height(0.9)
        hg_icon.next_to(bands[1], UP, buff=0.3)

        self.play(GrowFromCenter(hg_icon), run_time=0.8)

        # Circuit / rule icon above Generalization band
        rule_icon = self._make_circuit_icon(GEN_GREEN)
        rule_icon.set_height(0.9)
        rule_icon.next_to(bands[2], UP, buff=0.3)

        self.play(GrowFromCenter(rule_icon), run_time=0.8)

        # Connecting dotted arrows icon → icon
        conn1 = DashedLine(
            lut_icon.get_right(), hg_icon.get_left(),
            dash_length=0.08, color=GREY_B, stroke_width=1.5,
        )
        conn2 = DashedLine(
            hg_icon.get_right(), rule_icon.get_left(),
            dash_length=0.08, color=GREY_B, stroke_width=1.5,
        )
        self.play(
            ShowCreation(conn1), ShowCreation(conn2),
            run_time=0.7,
        )
        self.wait(0.3)
        # cumulative ≈ 13.4 s

        # ══════════════════════════════════════════════════════════
        # BEAT 4  Timeline compresses → inequality frame
        # 13.4 → ~18.5 s
        # ══════════════════════════════════════════════════════════

        timeline_all = VGroup(
            bands, labels, timeline_arrow, epoch_label,
            lut_icon, hg_icon, rule_icon, conn1, conn2,
        )

        # Shrink timeline upward
        self.play(
            timeline_all.animate.scale(0.55).move_to(UP * 2.8),
            run_time=1.5,
            rate_func=smooth,
        )

        # Build the memorable inequality
        fitting_text = Text("Fitting", font_size=36, color=MEM_RED, weight="BOLD")
        fitting_text.set_backstroke(BLACK, 5)
        neq = Tex(r"\neq", font_size=48, color=WHITE)
        neq.set_backstroke(BLACK, 5)
        understanding_text = Text("Understanding", font_size=36, color=GEN_GREEN, weight="BOLD")
        understanding_text.set_backstroke(BLACK, 5)

        inequality = VGroup(fitting_text, neq, understanding_text)
        inequality.arrange(RIGHT, buff=0.4)
        inequality.move_to(DOWN * 0.3)

        # Dramatic reveal
        self.play(
            FadeIn(fitting_text, shift=LEFT * 0.3),
            run_time=0.8,
        )
        self.play(
            Write(neq),
            run_time=0.6,
        )
        self.play(
            FadeIn(understanding_text, shift=RIGHT * 0.3),
            run_time=0.8,
        )
        self.wait(0.4)

        # Surrounding frame for the inequality
        ineq_frame = SurroundingRectangle(
            inequality, color=GREY_B, stroke_width=2.0, buff=0.4,
            corner_radius=0.12,
        )

        self.play(ShowCreation(ineq_frame), run_time=0.9)
        # cumulative ≈ 18.4 s

        # ══════════════════════════════════════════════════════════
        # BEAT 5  Final hold with subtle glow
        # 18.4 → 20.35 s
        # ══════════════════════════════════════════════════════════

        ineq_frame._pt = 0.0

        def glow(m, dt):
            m._pt += dt
            m.set_stroke(opacity=0.5 + 0.35 * np.sin(m._pt * 2.5))

        ineq_frame.add_updater(glow)

        self.wait(1.95)
        # cumulative ≈ 20.35 s

    # ── Helper: icon factories ────────────────────────────────────

    @staticmethod
    def _make_lut_icon(color):
        """Lookup-table icon: small grid of key-value pairs."""
        rows = VGroup()
        for i in range(3):
            key = Rectangle(
                width=0.35, height=0.2,
                fill_color=color, fill_opacity=0.7,
                stroke_width=0.5, stroke_color=color,
            )
            arrow = Line(ORIGIN, RIGHT * 0.15, stroke_color=GREY_B, stroke_width=1.5)
            val = Rectangle(
                width=0.35, height=0.2,
                fill_color=GREY_D, fill_opacity=0.6,
                stroke_width=0.5, stroke_color=GREY_C,
            )
            row = VGroup(key, arrow, val).arrange(RIGHT, buff=0.06)
            rows.add(row)
        rows.arrange(DOWN, buff=0.06)
        border = SurroundingRectangle(rows, color=color, stroke_width=1.5, buff=0.08)
        return VGroup(border, rows)

    @staticmethod
    def _make_hourglass_icon(color):
        """Hourglass icon from two triangles."""
        top = Polygon(
            UP * 0.4 + LEFT * 0.3,
            UP * 0.4 + RIGHT * 0.3,
            ORIGIN,
            fill_color=color, fill_opacity=0.5,
            stroke_color=color, stroke_width=1.5,
        )
        bottom = Polygon(
            ORIGIN,
            DOWN * 0.4 + LEFT * 0.3,
            DOWN * 0.4 + RIGHT * 0.3,
            fill_color=color, fill_opacity=0.3,
            stroke_color=color, stroke_width=1.5,
        )
        return VGroup(top, bottom)

    @staticmethod
    def _make_circuit_icon(color):
        """Simple circuit/rule icon: nodes connected by lines."""
        nodes = VGroup()
        positions = [LEFT * 0.35, ORIGIN, RIGHT * 0.35, UP * 0.3, DOWN * 0.3]
        for p in positions:
            dot = Dot(radius=0.06, color=color)
            dot.move_to(p)
            nodes.add(dot)
        edges = VGroup(
            Line(positions[0], positions[1], stroke_color=color, stroke_width=1.5),
            Line(positions[1], positions[2], stroke_color=color, stroke_width=1.5),
            Line(positions[1], positions[3], stroke_color=color, stroke_width=1.5),
            Line(positions[1], positions[4], stroke_color=color, stroke_width=1.5),
        )
        return VGroup(edges, nodes)
