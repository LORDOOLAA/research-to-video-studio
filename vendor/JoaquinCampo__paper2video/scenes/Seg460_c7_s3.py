from manimlib import *
import numpy as np


class Seg460_c7_s3(Scene):
    """
    Synthesis-board: dual-column frontier map.
    KNOWN (solid, bright) vs UNKNOWN (ghosted, desaturated).
    Misconception X-stamp + arrows to mechanistic interpretability.
    Target duration: 26.731 s
    """

    def construct(self):
        # ── colour language ───────────────────────────────────────
        KNOWN_BLUE = "#4FC3F7"
        UNKNOWN_GREY = "#90A4AE"
        EVIDENCE_GREEN = "#66BB6A"
        MYTH_RED = "#EF5350"
        INTERP_PURPLE = "#AB47BC"
        SLIDER_TEAL = "#26A69A"
        GHOST_OP = 0.30

        self.camera.background_rgba = [0, 0, 0, 1]

        # ══════════════════════════════════════════════════════════
        # BEAT 1  Inherited c7-s2 control board → shrink to shelf
        # 0 → ~2.4 s
        # ══════════════════════════════════════════════════════════

        # Build a compact three-knob control board as continuity anchor
        board_bg = RoundedRectangle(
            width=5.5, height=3.2, corner_radius=0.2,
            fill_color="#1B2631", fill_opacity=0.9,
            stroke_color=SLIDER_TEAL, stroke_width=2,
        )
        slider_names = ["Data", "Reg λ", "Noise σ"]
        slider_colors = [BLUE_C, YELLOW, RED_C]
        sliders = VGroup()
        for i, (name, col) in enumerate(zip(slider_names, slider_colors)):
            track = Line(LEFT * 1.8, RIGHT * 1.8, stroke_color=GREY_C, stroke_width=3)
            knob = Dot(radius=0.12, color=col)
            knob.move_to(track.point_from_proportion(0.5 + 0.15 * (i - 1)))
            label = Text(name, font_size=16, color=GREY_B)
            label.next_to(track, LEFT, buff=0.25)
            row = VGroup(track, knob, label)
            row.shift(UP * (1 - i) * 0.8)
            sliders.add(row)
        sliders.move_to(board_bg.get_center())
        lab_panel = VGroup(board_bg, sliders)

        self.add(lab_panel)
        self.wait(0.3)

        # Shrink to compact shelf icon at upper-left
        shelf_border = RoundedRectangle(
            width=1.6, height=1.0, corner_radius=0.1,
            stroke_color=SLIDER_TEAL, stroke_width=1.5,
            fill_color="#1B2631", fill_opacity=0.7,
        )
        shelf_border.to_corner(UL, buff=0.35)

        self.play(
            lab_panel.animate.scale(0.25).move_to(shelf_border.get_center()),
            FadeIn(shelf_border),
            run_time=1.8,
            rate_func=smooth,
        )
        shelf_icon = VGroup(shelf_border, lab_panel)
        self.wait(0.3)
        # cumulative ≈ 2.4 s

        # ══════════════════════════════════════════════════════════
        # BEAT 2  Draw dashed divider + column headers
        # 2.4 → ~4.8 s
        # ══════════════════════════════════════════════════════════

        divider = DashedLine(
            UP * 3.3, DOWN * 3.3,
            dash_length=0.12, color=GREY_C, stroke_width=1.5,
        )

        known_header = Text("KNOWN", font_size=28, color=KNOWN_BLUE, weight="BOLD")
        known_header.set_backstroke(BLACK, 4)
        known_header.move_to(UP * 2.7 + LEFT * 3.2)

        unknown_header = Text("OPEN MECHANISM", font_size=24, color=UNKNOWN_GREY, weight="BOLD")
        unknown_header.set_backstroke(BLACK, 4)
        unknown_header.set_opacity(0.55)
        unknown_header.move_to(UP * 2.7 + RIGHT * 3.0)

        self.play(ShowCreation(divider), run_time=1.0)
        self.play(
            FadeIn(known_header, shift=DOWN * 0.1),
            run_time=0.6,
        )
        self.play(
            FadeIn(unknown_header, shift=DOWN * 0.1),
            run_time=0.6,
        )
        self.wait(0.2)
        # cumulative ≈ 4.8 s

        # ══════════════════════════════════════════════════════════
        # BEAT 3  Three evidence tiles on KNOWN side
        # 4.8 → ~7.9 s
        # ══════════════════════════════════════════════════════════

        tile_data = [
            ("measurable delays", self._make_bar_icon),
            ("geometric structure", self._make_sine_icon),
            ("controlled knobs", self._make_toggle_icon),
        ]

        tiles = VGroup()
        for i, (label_text, icon_fn) in enumerate(tile_data):
            icon = icon_fn()
            icon.set_height(0.7)
            label = Text(label_text, font_size=16, color=WHITE)
            label.set_backstroke(BLACK, 3)

            check = Text("✓", font_size=20, color=EVIDENCE_GREEN, weight="BOLD")
            check.set_backstroke(BLACK, 3)

            tile_box = RoundedRectangle(
                width=2.8, height=1.1, corner_radius=0.08,
                fill_color="#1A2636", fill_opacity=0.85,
                stroke_color=KNOWN_BLUE, stroke_width=1.8,
            )
            icon.next_to(tile_box.get_left(), RIGHT, buff=0.2)
            label.next_to(icon, RIGHT, buff=0.2)
            check.next_to(tile_box.get_right(), LEFT, buff=0.2)

            tile = VGroup(tile_box, icon, label, check)
            tile.move_to(LEFT * 3.2 + UP * (0.8 - i * 1.35))
            tiles.add(tile)

        self.play(
            LaggedStart(
                *[GrowFromCenter(t) for t in tiles],
                lag_ratio=0.35,
            ),
            run_time=2.8,
        )
        self.wait(0.3)
        # cumulative ≈ 7.9 s

        # ══════════════════════════════════════════════════════════
        # BEAT 4  Ghosted neural network on UNKNOWN side
        # 7.9 → ~11.1 s
        # ══════════════════════════════════════════════════════════

        net_center = RIGHT * 3.0 + DOWN * 0.2
        layers = [3, 5, 5, 2]
        net_nodes = VGroup()
        net_edges = VGroup()
        layer_groups = []

        for li, n_nodes in enumerate(layers):
            x = net_center[0] + (li - 1.5) * 1.0
            group = VGroup()
            for ni in range(n_nodes):
                y = net_center[1] + (ni - (n_nodes - 1) / 2) * 0.55
                node = Circle(
                    radius=0.12,
                    stroke_color=UNKNOWN_GREY,
                    stroke_width=1.2,
                    stroke_opacity=GHOST_OP,
                    fill_color=UNKNOWN_GREY,
                    fill_opacity=GHOST_OP * 0.3,
                )
                node.move_to(np.array([x, y, 0]))
                group.add(node)
                net_nodes.add(node)
            layer_groups.append(group)

        # Edges between adjacent layers
        for li in range(len(layers) - 1):
            for n1 in layer_groups[li]:
                for n2 in layer_groups[li + 1]:
                    edge = Line(
                        n1.get_center(), n2.get_center(),
                        stroke_color=UNKNOWN_GREY,
                        stroke_width=0.6,
                        stroke_opacity=GHOST_OP * 0.5,
                    )
                    net_edges.add(edge)

        network = VGroup(net_edges, net_nodes)

        # Question marks in hidden layer nodes
        q_marks = VGroup()
        for node in list(layer_groups[1]) + list(layer_groups[2]):
            q = Text("?", font_size=14, color=UNKNOWN_GREY)
            q.set_opacity(0.5)
            q.move_to(node.get_center())
            q_marks.add(q)

        self.play(
            FadeIn(network, scale=0.9),
            run_time=1.5,
        )
        self.play(
            LaggedStart(
                *[FadeIn(q, scale=1.3) for q in q_marks],
                lag_ratio=0.06,
            ),
            run_time=1.2,
        )

        # Gentle pulse on question marks
        for q in q_marks:
            q._t = np.random.uniform(0, TAU)

        def pulse_q(m, dt):
            m._t += dt * 2.5
            m.set_opacity(0.35 + 0.2 * np.sin(m._t))

        for q in q_marks:
            q.add_updater(pulse_q)

        self.wait(0.5)
        # cumulative ≈ 11.1 s

        # ══════════════════════════════════════════════════════════
        # BEAT 5  Magnifying glass over network center
        # 11.1 → ~13.95 s
        # ══════════════════════════════════════════════════════════

        lens_center = net_center + UP * 0.1
        lens_circle = Circle(
            radius=0.55,
            stroke_color=WHITE,
            stroke_width=2.5,
            fill_color=WHITE,
            fill_opacity=0.06,
        )
        lens_circle.move_to(lens_center)
        handle = Line(
            lens_center + DR * 0.5,
            lens_center + DR * 1.1,
            stroke_color=GREY_A,
            stroke_width=4,
        )
        magnifier = VGroup(lens_circle, handle)

        self.play(GrowFromCenter(magnifier), run_time=1.0)

        # Brief peek: flash algebraic symbols inside, then revert to ?
        peek_text = Tex(r"f(x) = x^2 \bmod p", font_size=22, color=KNOWN_BLUE)
        peek_text.move_to(lens_center)
        peek_text.set_height(0.35)
        self.play(FadeIn(peek_text, scale=0.8), run_time=0.6)
        self.play(
            FadeOut(peek_text, scale=0.8),
            run_time=0.5,
        )

        # Revert signal: flash a big ? inside
        big_q = Text("?", font_size=32, color=UNKNOWN_GREY, weight="BOLD")
        big_q.move_to(lens_center)
        self.play(FadeIn(big_q, scale=1.4), run_time=0.4)
        self.play(FadeOut(big_q), run_time=0.3)
        self.wait(0.15)
        # cumulative ≈ 13.95 s

        # ══════════════════════════════════════════════════════════
        # BEAT 6  Misconception X-stamp: observe ≠ explain
        # 13.95 → ~18.05 s
        # ══════════════════════════════════════════════════════════

        myth_eq = Text("observe = explain", font_size=30, color=GREY_A)
        myth_eq.set_backstroke(BLACK, 4)
        myth_eq.move_to(DOWN * 2.5)

        self.play(FadeIn(myth_eq, shift=UP * 0.15), run_time=0.8)
        self.wait(0.8)

        # Shake
        original_pos = myth_eq.get_center().copy()
        shake_anims = []
        for dx in [0.15, -0.15, 0.1, -0.1, 0.05]:
            shake_anims.append(
                myth_eq.animate.shift(RIGHT * dx)
            )
        for anim in shake_anims:
            self.play(anim, run_time=0.12)
        myth_eq.move_to(original_pos)
        # cumulative ≈ 16.15 s

        # Red X stamp
        x_stamp = VGroup(
            Line(UL * 0.6, DR * 0.6, stroke_color=MYTH_RED, stroke_width=8),
            Line(UR * 0.6, DL * 0.6, stroke_color=MYTH_RED, stroke_width=8),
        )
        x_stamp.move_to(myth_eq.get_center())

        self.play(
            FadeIn(x_stamp, scale=1.4),
            myth_eq.animate.set_opacity(0.3),
            run_time=0.8,
        )
        self.wait(0.4)

        # Fade out crossed myth
        self.play(
            FadeOut(VGroup(myth_eq, x_stamp), shift=DOWN * 0.3),
            run_time=0.7,
        )
        # cumulative ≈ 18.05 s

        # ══════════════════════════════════════════════════════════
        # BEAT 7  Arrows → Mechanistic Interpretability banner
        # 18.05 → ~21.35 s
        # ══════════════════════════════════════════════════════════

        banner = RoundedRectangle(
            width=3.8, height=0.75, corner_radius=0.12,
            fill_color=INTERP_PURPLE, fill_opacity=0.85,
            stroke_color=INTERP_PURPLE, stroke_width=2,
        )
        banner.move_to(DOWN * 2.6 + RIGHT * 2.5)
        banner_text = Text(
            "Mechanistic\nInterpretability",
            font_size=18, color=WHITE, weight="BOLD",
        )
        banner_text.move_to(banner.get_center())
        banner_grp = VGroup(banner, banner_text)

        # Three arrows from unknown side to banner
        arrow_starts = [
            net_center + DOWN * 1.2 + LEFT * 0.5,
            net_center + DOWN * 1.2,
            net_center + DOWN * 1.2 + RIGHT * 0.5,
        ]
        arrows = VGroup()
        for start in arrow_starts:
            arr = Arrow(
                start, banner.get_top() + UP * 0.05,
                stroke_color=INTERP_PURPLE,
                stroke_width=2.5,
                buff=0.1,
                max_tip_length_to_length_ratio=0.15,
            )
            arrows.add(arr)

        self.play(
            LaggedStart(
                *[GrowArrow(a) for a in arrows],
                lag_ratio=0.25,
            ),
            run_time=1.8,
        )
        self.play(
            DrawBorderThenFill(banner),
            FadeIn(banner_text, shift=UP * 0.05),
            run_time=1.2,
        )
        self.wait(0.3)
        # cumulative ≈ 21.35 s

        # ══════════════════════════════════════════════════════════
        # BEAT 8  Converge into frontier-map tableau + hold
        # 21.35 → 26.731 s
        # ══════════════════════════════════════════════════════════

        # Gather all elements and tighten composition
        all_elements = VGroup(
            shelf_icon, divider, known_header, unknown_header,
            tiles, network, q_marks, magnifier,
            arrows, banner_grp,
        )

        # Frame label
        frame_label = Text(
            "Grokking Frontier Map", font_size=22, color=GREY_B,
        )
        frame_label.set_backstroke(BLACK, 4)
        frame_label.to_edge(DOWN, buff=0.35)

        frame_border = SurroundingRectangle(
            all_elements, color=GREY_C, stroke_width=1.8, buff=0.35,
        )

        self.play(
            all_elements.animate.scale(0.88).move_to(UP * 0.15),
            run_time=2.0,
        )
        self.play(
            ShowCreation(frame_border),
            FadeIn(frame_label, shift=UP * 0.1),
            run_time=1.2,
        )
        # cumulative ≈ 24.55 s

        # Subtle glow pulse on border
        frame_border._pt = 0.0

        def glow(m, dt):
            m._pt += dt
            m.set_stroke(opacity=0.5 + 0.3 * np.sin(m._pt * 3.0))

        frame_border.add_updater(glow)

        # Final hold
        self.wait(2.18)
        # cumulative ≈ 26.73 s

    # ── Helper: icon factories ────────────────────────────────────

    @staticmethod
    def _make_bar_icon():
        """Small bar-chart icon."""
        bars = VGroup()
        heights = [0.3, 0.5, 0.7, 0.4]
        for i, h in enumerate(heights):
            bar = Rectangle(
                width=0.12, height=h,
                fill_color="#4FC3F7", fill_opacity=0.9,
                stroke_width=0,
            )
            bar.move_to(RIGHT * i * 0.18, DOWN)
            bars.add(bar)
        bars.center()
        return bars

    @staticmethod
    def _make_sine_icon():
        """Small sine-curve icon."""
        curve = ParametricCurve(
            lambda t: np.array([t, 0.25 * np.sin(t * 3), 0]),
            t_range=(-1.0, 1.0, 0.05),
            stroke_color="#4FC3F7",
            stroke_width=2.5,
        )
        return curve

    @staticmethod
    def _make_toggle_icon():
        """Small toggle-switch icon."""
        track = RoundedRectangle(
            width=0.7, height=0.3, corner_radius=0.15,
            fill_color=GREY_D, fill_opacity=0.8,
            stroke_color=GREY_B, stroke_width=1,
        )
        knob = Circle(
            radius=0.11,
            fill_color="#4FC3F7", fill_opacity=1.0,
            stroke_width=0,
        )
        knob.move_to(track.get_right() + LEFT * 0.18)
        return VGroup(track, knob)
