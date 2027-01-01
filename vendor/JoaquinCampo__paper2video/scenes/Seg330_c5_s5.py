from manimlib import *
import numpy as np


class Seg330_c5_s5(Scene):
    """
    Worked-example: dual-panel converging evidence showing
    modular-arithmetic embeddings arranging into a circle / helix,
    and S5 permutation embeddings forming distinct clusters —
    unified into a single evidence frame proving structure learning.
    Target duration: 27.776 s
    """

    def construct(self):
        # ── color language ──────────────────────────────────────
        MOD_COLOR = BLUE_C
        S5_COLOR = TEAL_C
        GUIDE_COLOR = GREY_B
        EVIDENCE_COLOR = GREEN_C
        EMBED_COLOR = YELLOW
        HELIX_COLOR = BLUE_B

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── ACT 1  Morph landscape → 2D scatter (0 → ~6 s) ─────
        # Continuity anchor: optimization landscape from c5-s4
        # Represented as a small contour surface that flattens into a scatter

        # Fake contour rings as proxy for optimization landscape
        contour_rings = VGroup()
        for r in [2.0, 1.5, 1.0, 0.5]:
            ring = Circle(radius=r, stroke_color=interpolate_color(BLUE_E, WHITE, r / 2.0), stroke_width=1.5)
            contour_rings.add(ring)
        contour_rings.center()
        contour_label = Text("loss landscape", font_size=20, color=GREY_B)
        contour_label.set_backstroke(BLACK, 3)
        contour_label.next_to(contour_rings, UP, buff=0.25)
        self.add(contour_rings, contour_label)

        # Generate ~50 random dots (will become embedding scatter)
        rng = np.random.RandomState(42)
        n_dots = 50
        random_positions = rng.randn(n_dots, 2) * 1.5
        dots = VGroup()
        # Color by modular-arithmetic index (mod 13)
        for i in range(n_dots):
            hue = (i % 13) / 13.0
            color = color_gradient([RED, YELLOW, GREEN, BLUE, RED], 100)[int(hue * 99)]
            dot = Dot(
                point=np.array([random_positions[i, 0], random_positions[i, 1], 0]),
                radius=0.06,
                color=color,
            )
            dot.set_opacity(0.0)
            dots.add(dot)

        # Flatten contours → scatter
        self.play(
            contour_rings.animate.set_stroke(opacity=0.0),
            FadeOut(contour_label, shift=UP * 0.2),
            *[dot.animate.set_opacity(0.85) for dot in dots],
            run_time=2.0,
        )
        self.remove(contour_rings)

        scatter_label = Text("output embeddings", font_size=22, color=EMBED_COLOR)
        scatter_label.set_backstroke(BLACK, 4)
        scatter_label.to_edge(UP, buff=0.4)
        self.play(FadeIn(scatter_label, shift=DOWN * 0.15), run_time=0.8)
        self.wait(0.4)
        # cumulative ≈ 3.2 s

        # ── Split into dual panels ──────────────────────────────
        divider = DashedLine(
            UP * 3.2, DOWN * 3.2,
            color=GREY_C, stroke_width=1, dash_length=0.12,
        )
        mod_title = Text("Modular Arithmetic", font_size=22, color=MOD_COLOR)
        mod_title.set_backstroke(BLACK, 4)
        mod_title.move_to(UP * 2.8 + LEFT * 3.2)
        s5_title = Text("S₅ Permutations", font_size=22, color=S5_COLOR)
        s5_title.set_backstroke(BLACK, 4)
        s5_title.move_to(UP * 2.8 + RIGHT * 3.2)

        self.play(
            ShowCreation(divider),
            scatter_label.animate.set_opacity(0.0),
            run_time=0.8,
        )
        self.remove(scatter_label)
        self.play(
            FadeIn(mod_title, shift=DOWN * 0.1),
            FadeIn(s5_title, shift=DOWN * 0.1),
            run_time=0.7,
        )
        # cumulative ≈ 4.7 s

        # ── ACT 2  Left panel: dots → unit circle (4.7 → ~12 s) ──

        # Move left-half dots toward circular positions
        left_dots = VGroup(*dots[:25])
        right_dots = VGroup(*dots[25:])

        # Shift left half to left panel
        for dot in left_dots:
            dot.generate_target()
            pos = dot.get_center()
            dot.target.move_to(np.array([pos[0] - 3.2, pos[1], 0]))
        # Shift right half to right panel
        for dot in right_dots:
            dot.generate_target()
            pos = dot.get_center()
            dot.target.move_to(np.array([pos[0] + 3.2, pos[1], 0]))

        self.play(
            *[MoveToTarget(d) for d in left_dots],
            *[MoveToTarget(d) for d in right_dots],
            run_time=1.0,
        )
        # cumulative ≈ 5.7 s

        # Unit circle guide (faint)
        circle_center = LEFT * 3.2
        circle_guide = Circle(
            radius=1.6, stroke_color=GUIDE_COLOR, stroke_width=1.2, stroke_opacity=0.4,
        )
        circle_guide.move_to(circle_center)
        self.play(ShowCreation(circle_guide), run_time=0.8)

        # Animate left dots settling onto the unit circle
        for i, dot in enumerate(left_dots):
            angle = (i / 25) * TAU
            target_pos = circle_center + 1.6 * np.array([np.cos(angle), np.sin(angle), 0])
            dot.generate_target()
            dot.target.move_to(target_pos)

        self.play(
            *[MoveToTarget(d) for d in left_dots],
            run_time=2.5,
            rate_func=smooth,
        )

        circ_label = Text("cyclic group Z₁₃", font_size=18, color=MOD_COLOR)
        circ_label.set_backstroke(BLACK, 3)
        circ_label.next_to(circle_guide, DOWN, buff=0.25)
        self.play(FadeIn(circ_label, shift=UP * 0.1), run_time=0.6)
        self.wait(0.4)
        # cumulative ≈ 10.0 s

        # ── ACT 2b  Helix extrusion (10 → ~13.5 s) ──────────────
        # Show the 2D circle becoming a 3D helical trace
        helix_trace = ParametricCurve(
            lambda t: np.array([
                circle_center[0] + 1.6 * np.cos(t),
                -1.0 + 0.6 * t / TAU,     # vertical spread to suggest depth
                0,
            ]),
            t_range=(0, 2 * TAU, 0.05),
            stroke_color=HELIX_COLOR,
            stroke_width=2,
            stroke_opacity=0.7,
        )

        depth_label = Text("3D helix", font_size=16, color=HELIX_COLOR)
        depth_label.set_backstroke(BLACK, 3)
        depth_label.next_to(helix_trace, RIGHT, buff=0.15)

        # Fade out circle, draw helix
        self.play(
            left_dots.animate.set_opacity(0.3),
            circle_guide.animate.set_stroke(opacity=0.15),
            ShowCreation(helix_trace),
            run_time=2.5,
        )
        self.play(FadeIn(depth_label, shift=LEFT * 0.1), run_time=0.6)
        self.wait(0.4)
        # cumulative ≈ 13.5 s

        # ── ACT 3  Right panel: random dots → clusters (13.5 → ~20 s) ─

        # Define 5 cluster centers for S5's conjugacy classes
        cluster_centers = [
            RIGHT * 3.2 + UP * 1.2 + LEFT * 0.6,
            RIGHT * 3.2 + UP * 1.2 + RIGHT * 0.8,
            RIGHT * 3.2 + DOWN * 0.3,
            RIGHT * 3.2 + DOWN * 1.2 + LEFT * 0.7,
            RIGHT * 3.2 + DOWN * 1.2 + RIGHT * 0.7,
        ]
        cluster_colors = [RED_C, ORANGE, YELLOW, GREEN_C, TEAL_C]

        # Assign each right dot to a cluster
        for i, dot in enumerate(right_dots):
            c_idx = i % 5
            offset = rng.randn(2) * 0.25
            target_pos = cluster_centers[c_idx] + np.array([offset[0], offset[1], 0])
            dot.generate_target()
            dot.target.move_to(target_pos)
            dot.target.set_color(cluster_colors[c_idx])

        self.play(
            *[MoveToTarget(d) for d in right_dots],
            run_time=2.5,
            rate_func=smooth,
        )

        # Draw cluster boundary ellipses
        cluster_ellipses = VGroup()
        for c_idx in range(5):
            ell = Circle(radius=0.5, stroke_color=cluster_colors[c_idx], stroke_width=1.2, stroke_opacity=0.5)
            ell.move_to(cluster_centers[c_idx])
            ell.stretch(1.3, 0)
            ell.stretch(0.7, 1)
            cluster_ellipses.add(ell)

        self.play(
            *[ShowCreation(e) for e in cluster_ellipses],
            run_time=1.5,
        )

        cluster_label = Text("conjugacy classes", font_size=18, color=S5_COLOR)
        cluster_label.set_backstroke(BLACK, 3)
        cluster_label.next_to(VGroup(*cluster_ellipses), DOWN, buff=0.25)
        self.play(FadeIn(cluster_label, shift=UP * 0.1), run_time=0.6)
        self.wait(0.5)
        # cumulative ≈ 18.6 s

        # ── ACT 4  Unify: evidence frame (18.6 → ~27.776 s) ─────

        # Bring both panels together — draw a converging evidence box
        evidence_box = SurroundingRectangle(
            VGroup(circle_guide, helix_trace, *cluster_ellipses),
            color=EVIDENCE_COLOR,
            stroke_width=2.5,
            buff=0.5,
        )

        evidence_text = Text(
            "structure learned, not memorized",
            font_size=26,
            color=EVIDENCE_COLOR,
        )
        evidence_text.set_backstroke(BLACK, 5)
        evidence_text.to_edge(DOWN, buff=0.45)

        # Fade divider, bring evidence frame
        self.play(
            FadeOut(divider),
            run_time=0.6,
        )
        self.play(
            ShowCreation(evidence_box),
            run_time=1.5,
        )
        self.play(
            FadeIn(evidence_text, shift=UP * 0.2),
            run_time=1.0,
        )
        # cumulative ≈ 21.7 s

        # Restore left dots, subtle glow pulse on evidence
        self.play(
            left_dots.animate.set_opacity(0.85),
            circle_guide.animate.set_stroke(opacity=0.4),
            run_time=1.0,
        )

        # Pulse updater on evidence text
        evidence_text._pulse_t = 0.0

        def pulse(m, dt):
            m._pulse_t += dt
            m.set_opacity(0.8 + 0.2 * np.sin(m._pulse_t * 2.5))

        evidence_text.add_updater(pulse)
        # cumulative ≈ 22.7 s

        # Camera slowly pushes in to center the evidence
        self.play(
            self.frame.animate.scale(0.88).move_to(DOWN * 0.2),
            run_time=2.5,
        )
        # cumulative ≈ 25.2 s

        # Final hold with everything alive
        self.wait(2.576)
        # cumulative ≈ 27.776 s
