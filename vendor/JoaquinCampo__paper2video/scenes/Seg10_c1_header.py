from manimlib import *
import numpy as np


class Seg10_c1_header(Scene):
    """
    Problem-contrast: memorization vs generalization split panel.
    A neural network aces training but fails on unseen data.
    Target duration: 28.352 s
    """

    def construct(self):
        # ── colour palette ─────────────────────────────────────
        NODE_COLOR = BLUE_C
        EDGE_COLOR = GREY_B
        GREEN_ACC = GREEN_C
        RED_ACC = RED_C
        DIVIDER_COLOR = GREY_A
        BG_DIM = "#1a1a2e"

        self.camera.background_rgba = [0, 0, 0, 1]

        # ════════════════════════════════════════════════════════
        # BEAT 1 — Build 3-layer neural network (0 → ~8.5 s)
        # ════════════════════════════════════════════════════════

        layer_sizes = [4, 6, 4]
        layer_x = [-2.5, 0, 2.5]
        v_spacing = 0.75
        node_radius = 0.18

        layers = []  # list of VGroups of Dots
        all_nodes = VGroup()
        for li, (n, x) in enumerate(zip(layer_sizes, layer_x)):
            layer = VGroup()
            y_start = (n - 1) * v_spacing / 2
            for ni in range(n):
                dot = Dot(
                    point=np.array([x, y_start - ni * v_spacing, 0]),
                    radius=node_radius,
                    color=NODE_COLOR,
                    fill_opacity=0.9,
                )
                layer.add(dot)
            layers.append(layer)
            all_nodes.add(layer)

        # Centre the network vertically
        all_nodes.move_to(ORIGIN)

        # Build edges between consecutive layers
        edges = VGroup()
        for l_from, l_to in zip(layers[:-1], layers[1:]):
            for n_from in l_from:
                for n_to in l_to:
                    edge = Line(
                        n_from.get_center(), n_to.get_center(),
                        stroke_color=EDGE_COLOR,
                        stroke_width=1.5,
                        stroke_opacity=0.5,
                    )
                    edges.add(edge)

        # Animate: fade in nodes layer-by-layer, then staggered edges
        for li, layer in enumerate(layers):
            self.play(
                LaggedStart(
                    *[FadeIn(n, scale=0.5) for n in layer],
                    lag_ratio=0.12,
                ),
                run_time=0.8,
            )
        # cumulative ≈ 2.4 s

        self.play(
            LaggedStart(
                *[ShowCreation(e) for e in edges],
                lag_ratio=0.02,
            ),
            run_time=1.5,
        )
        # cumulative ≈ 3.9 s

        # Pulse edges to show the network is "alive"
        self.play(
            *[e.animate.set_stroke(opacity=0.8) for e in edges],
            run_time=0.6,
        )
        self.play(
            *[e.animate.set_stroke(opacity=0.4) for e in edges],
            run_time=0.6,
        )
        # cumulative ≈ 5.1 s

        network = VGroup(all_nodes, edges)

        # Title label
        title = Text("Neural Network", font_size=30, color=WHITE)
        title.set_backstroke(BLACK, 4)
        title.next_to(network, UP, buff=0.5)
        self.play(FadeIn(title, shift=DOWN * 0.15), run_time=0.7)
        self.wait(0.5)
        # cumulative ≈ 6.3 s

        # ════════════════════════════════════════════════════════
        # BEAT 2 — Training accuracy ramps to 99.8% (6.3 → ~14 s)
        # Edges shift to green as accuracy climbs
        # ════════════════════════════════════════════════════════

        # Shrink network to left half to make room for counter
        self.play(
            FadeOut(title),
            network.animate.scale(0.75).move_to(LEFT * 0.5 + DOWN * 0.2),
            run_time=1.2,
        )
        # cumulative ≈ 7.5 s

        # Training accuracy counter — top-left
        train_label = Text("Train Accuracy", font_size=22, color=GREEN_ACC)
        train_label.to_corner(UL, buff=0.6)
        train_pct = Text("0.0%", font_size=40, color=GREEN_ACC, weight="BOLD")
        train_pct.set_backstroke(BLACK, 4)
        train_pct.next_to(train_label, DOWN, buff=0.2)

        self.play(
            FadeIn(train_label, shift=DOWN * 0.1),
            FadeIn(train_pct, shift=DOWN * 0.1),
            run_time=0.6,
        )
        # cumulative ≈ 8.1 s

        # Animate counter from 0% → 99.8% while edges turn green
        counter_tracker = ValueTracker(0)

        def update_counter(m):
            val = counter_tracker.get_value()
            new_text = f"{val:.1f}%"
            new_m = Text(new_text, font_size=40, color=GREEN_ACC, weight="BOLD")
            new_m.set_backstroke(BLACK, 4)
            new_m.move_to(m)
            m.become(new_m)

        train_pct.add_updater(update_counter)

        # Edges shift green proportionally
        original_edge_colors = [EDGE_COLOR] * len(edges)

        def update_edges(grp):
            alpha = counter_tracker.get_value() / 100.0
            for e in grp:
                e.set_stroke(
                    color=interpolate_color(EDGE_COLOR, GREEN_ACC, alpha),
                    opacity=0.4 + 0.4 * alpha,
                )

        edges.add_updater(update_edges)

        self.play(
            counter_tracker.animate.set_value(99.8),
            run_time=3.5,
            rate_func=rush_into,
        )
        train_pct.remove_updater(update_counter)
        edges.remove_updater(update_edges)
        # cumulative ≈ 11.6 s

        # Flash the network green briefly
        green_flash = SurroundingRectangle(
            network, color=GREEN_ACC, stroke_width=3, buff=0.3,
        )
        green_flash.set_fill(GREEN_ACC, opacity=0.08)
        self.play(FadeIn(green_flash), run_time=0.4)
        self.play(FadeOut(green_flash), run_time=0.4)
        self.wait(0.5)
        # cumulative ≈ 12.9 s

        # ════════════════════════════════════════════════════════
        # BEAT 3 — Split panel: test side fails (12.9 → ~24 s)
        # ════════════════════════════════════════════════════════

        # Vertical divider
        divider = Line(
            UP * 3.5, DOWN * 3.5,
            stroke_color=DIVIDER_COLOR,
            stroke_width=2.5,
        )
        self.play(GrowFromCenter(divider), run_time=0.8)
        # cumulative ≈ 13.7 s

        # Shift the training side left
        train_side = VGroup(network, train_label, train_pct)
        self.play(
            train_side.animate.shift(LEFT * 1.8).scale(0.8),
            run_time=1.0,
        )
        # cumulative ≈ 14.7 s

        # Create a copy of the network for the test side (right panel)
        test_network = network.copy()
        test_network.move_to(RIGHT * 3.0 + DOWN * 0.2)
        # Reset edges to grey/red tint
        test_edges = test_network[1]
        for e in test_edges:
            e.set_stroke(color=RED_ACC, opacity=0.3)
        test_nodes = test_network[0]
        for layer in test_nodes:
            for node in layer:
                node.set_color(interpolate_color(NODE_COLOR, RED_ACC, 0.4))

        # Red static overlay — flickering noise rectangles
        static_rects = VGroup()
        np.random.seed(42)
        for _ in range(12):
            r = Rectangle(
                width=np.random.uniform(0.15, 0.5),
                height=np.random.uniform(0.1, 0.35),
                fill_color=RED_ACC,
                fill_opacity=np.random.uniform(0.05, 0.15),
                stroke_width=0,
            )
            r.move_to(
                test_network.get_center()
                + np.array([
                    np.random.uniform(-1.5, 1.5),
                    np.random.uniform(-1.2, 1.2),
                    0,
                ])
            )
            static_rects.add(r)

        self.play(
            FadeIn(test_network, shift=LEFT * 0.3),
            LaggedStart(
                *[FadeIn(r, scale=0.7) for r in static_rects],
                lag_ratio=0.05,
            ),
            run_time=1.5,
        )
        # cumulative ≈ 16.2 s

        # Test accuracy counter — top-right, stuck near random
        test_label = Text("Test Accuracy", font_size=22, color=RED_ACC)
        test_label.to_corner(UR, buff=0.6)
        test_pct = Text("0.0%", font_size=40, color=RED_ACC, weight="BOLD")
        test_pct.set_backstroke(BLACK, 4)
        test_pct.next_to(test_label, DOWN, buff=0.2)

        self.play(
            FadeIn(test_label, shift=DOWN * 0.1),
            FadeIn(test_pct, shift=DOWN * 0.1),
            run_time=0.6,
        )
        # cumulative ≈ 16.8 s

        # Animate test counter — jitters around random baseline (~50%)
        test_tracker = ValueTracker(0)

        def update_test_counter(m):
            val = test_tracker.get_value()
            new_text = f"{val:.1f}%"
            new_m = Text(new_text, font_size=40, color=RED_ACC, weight="BOLD")
            new_m.set_backstroke(BLACK, 4)
            new_m.move_to(m)
            m.become(new_m)

        test_pct.add_updater(update_test_counter)

        self.play(
            test_tracker.animate.set_value(51.2),
            run_time=2.0,
            rate_func=there_and_back_with_pause,
        )
        # Settle at random-guess level
        self.play(
            test_tracker.animate.set_value(49.7),
            run_time=0.8,
        )
        test_pct.remove_updater(update_test_counter)
        # cumulative ≈ 19.6 s

        # ── Contrast labels ──
        left_verdict = Text("Memorized", font_size=26, color=GREEN_ACC, weight="BOLD")
        left_verdict.set_backstroke(BLACK, 4)
        left_verdict.next_to(train_side, DOWN, buff=0.35)

        right_verdict = Text("Random Guess", font_size=26, color=RED_ACC, weight="BOLD")
        right_verdict.set_backstroke(BLACK, 4)
        right_verdict.next_to(test_network, DOWN, buff=0.35)

        self.play(
            FadeIn(left_verdict, shift=UP * 0.15),
            FadeIn(right_verdict, shift=UP * 0.15),
            run_time=1.0,
        )
        self.wait(0.8)
        # cumulative ≈ 21.4 s

        # ════════════════════════════════════════════════════════
        # BEAT 4 — Resolve: surprise question (21.4 → 28.35 s)
        # Collapse split, zoom to center question mark
        # ════════════════════════════════════════════════════════

        # Fade the split panels to dimmed state
        all_panel_content = VGroup(
            train_side, test_network, static_rects,
            train_label, train_pct, test_label, test_pct,
            left_verdict, right_verdict,
        )
        self.play(
            all_panel_content.animate.set_opacity(0.25),
            run_time=1.2,
        )
        # cumulative ≈ 22.6 s

        # Big question emerges over the divider
        question = Text("?", font_size=120, color=YELLOW, weight="BOLD")
        question.set_backstroke(BLACK, 6)
        question.move_to(ORIGIN + UP * 0.3)

        subtitle = Text(
            "What went wrong?",
            font_size=32,
            color=GREY_A,
        )
        subtitle.set_backstroke(BLACK, 4)
        subtitle.next_to(question, DOWN, buff=0.4)

        self.play(
            FadeIn(question, scale=2.0),
            run_time=1.2,
        )
        self.play(
            FadeIn(subtitle, shift=UP * 0.15),
            run_time=0.8,
        )
        # cumulative ≈ 24.6 s

        # Pulse the question mark with an updater
        question._pulse_t = 0.0

        def pulse_q(m, dt):
            m._pulse_t += dt
            s = 1.0 + 0.03 * np.sin(m._pulse_t * 4)
            m.scale(s / m._pulse_t_prev_s if hasattr(m, "_pulse_t_prev_s") else 1.0)
            m._pulse_t_prev_s = s

        question._pulse_t_prev_s = 1.0
        question.add_updater(pulse_q)

        self.wait(1.5)
        # cumulative ≈ 26.1 s

        # Camera push toward the question
        self.play(
            self.frame.animate.scale(0.85).move_to(UP * 0.3),
            divider.animate.set_stroke(opacity=0.3),
            run_time=2.252,
        )
        # cumulative ≈ 28.352 s
