"""
Full component showcase — exercises every module in the library.

Run:
    cd /Users/joaquincamponario/Documents/Pento/PP/manim && \
    .venv/bin/manimgl ../paper2video/scenes/demo_showcase.py ComponentShowcase -w
"""

from manimlib import *
import numpy as np
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from components.brand import (
    set_pp_background, pp_title, pp_text, pp_label, pp_tex,
    BG_DEEP, BG_SURFACE, BG_ELEVATED,
    AMBER, AMBER_LIGHT, AMBER_DARK,
    LAVENDER, LAVENDER_LIGHT,
    POSITIVE, NEGATIVE,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, STROKE_DIM,
)
from components.blocks import (
    arch_block, arch_block_icon, network_silhouette,
    kv_pair, kv_grid, bar_gauge, animate_bar_fill, labeled_scatter,
)
from components.curves import (
    pp_axes, sigmoid_curve, plateau_then_drop,
    dual_curve_pair, regime_band, threshold_line, epoch_marker,
)
from components.layout import (
    pipeline_flow, pipeline_flow_vertical, split_panel, fan_out, two_tower,
)
from components.animations import (
    staggered_entrance, draw_pipeline, trace_curve,
    add_pulse, add_stroke_pulse, add_gentle_bob,
    ghost_and_shrink, cross_out, camera_zoom, animated_counter,
)
from components.surfaces import loss_landscape, gradient_descent_path
from components.math_visuals import (
    colored_equation, equation_highlight, transform_machine,
    derivation_step, small_multiples_grid,
)
from components.ml_visuals import (
    neural_net, neural_net_compact, weight_matrix,
    embedding_vector, attention_arc, token_row, attention_pattern,
)


class ComponentShowcase(Scene):
    """Sequential showcase of every component in the library."""

    def construct(self):
        set_pp_background(self)

        # ═══════════════════════════════════════════════════
        # 1. TITLE CARD (0 → 2.5s)
        # ═══════════════════════════════════════════════════
        title = pp_title("p2v Component Library", font_size=42, color=AMBER)
        subtitle = pp_text("Visual primitives for paper-to-video", font_size=22, color=TEXT_SECONDARY)
        subtitle.next_to(title, DOWN, buff=0.3)

        # Amber underline (PP signature)
        underline = Line(LEFT * 3, RIGHT * 3, stroke_color=AMBER, stroke_width=2)
        underline.next_to(title, DOWN, buff=0.1)

        self.play(Write(title), run_time=0.8)
        self.play(ShowCreation(underline), FadeIn(subtitle, shift=UP * 0.1), run_time=0.7)
        self.wait(1.0)
        self.play(FadeOut(VGroup(title, underline, subtitle)), run_time=0.5)
        # cumul ≈ 3.0s

        # ═══════════════════════════════════════════════════
        # 2. BRAND PALETTE (3.0 → 6.0s)
        # ═══════════════════════════════════════════════════
        section = pp_text("brand.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        palette_colors = [
            ("AMBER", AMBER), ("AMBER_LIGHT", AMBER_LIGHT),
            ("LAVENDER", LAVENDER), ("LAVENDER_LIGHT", LAVENDER_LIGHT),
            ("POSITIVE", POSITIVE), ("NEGATIVE", NEGATIVE),
            ("TEXT_PRIMARY", TEXT_PRIMARY), ("TEXT_SECONDARY", TEXT_SECONDARY),
            ("BG_SURFACE", BG_SURFACE), ("STROKE_DIM", STROKE_DIM),
        ]

        swatches = VGroup()
        for name, color in palette_colors:
            swatch = Square(side_length=0.5)
            swatch.set_fill(color, 1.0)
            swatch.set_stroke(STROKE_DIM, 1)
            label = pp_label(name, font_size=10, color=TEXT_SECONDARY)
            label.next_to(swatch, DOWN, buff=0.08)
            swatches.add(VGroup(swatch, label))

        swatches.arrange_in_grid(n_rows=2, n_cols=5, buff=0.4)
        swatches.move_to(UP * 1.5)

        # Typography samples
        typo = VGroup(
            pp_title("pp_title — Section Title", font_size=28),
            pp_text("pp_text — Body text with backstroke", font_size=22),
            pp_label("pp_label — Annotation label", font_size=18),
        )
        typo.arrange(DOWN, buff=0.25, aligned_edge=LEFT)
        typo.move_to(DOWN * 1.5)

        # Tex sample with t2c (CORRECT way to color equations)
        tex_sample = Tex(
            R"f(x) = \alpha x^2 + \beta x + \gamma",
            t2c={R"\alpha": AMBER, R"\beta": LAVENDER, R"\gamma": POSITIVE},
            font_size=36, color=TEXT_PRIMARY,
        )
        tex_sample.set_backstroke(BG_DEEP, 4)
        tex_sample.next_to(typo, DOWN, buff=0.4)

        self.play(
            LaggedStart(*(FadeIn(s, scale=0.8) for s in swatches), lag_ratio=0.06),
            run_time=1.0,
        )
        self.play(
            LaggedStart(*(FadeIn(t, shift=RIGHT * 0.2) for t in typo), lag_ratio=0.15),
            run_time=0.8,
        )
        self.play(Write(tex_sample), run_time=1.0)
        self.wait(0.5)

        self.play(FadeOut(VGroup(swatches, typo, tex_sample, section)), run_time=0.4)
        # cumul ≈ 6.7s

        # ═══════════════════════════════════════════════════
        # 3. ARCHITECTURE BLOCKS (6.7 → 10.5s)
        # ═══════════════════════════════════════════════════
        section = pp_text("blocks.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        # Full arch_block
        block1 = arch_block("Home Mixer", "gRPC Server", accent_color="#4DB6AC", width=2.5, height=1.6)
        block2 = arch_block("Phoenix", "JAX / ML", accent_color=POSITIVE, width=2.5, height=1.6)
        block3 = arch_block("Blender", "Final Ranking", accent_color=LAVENDER, width=2.5, height=1.6)

        blocks_row = VGroup(block1, block2, block3)
        blocks_row.arrange(RIGHT, buff=0.8)
        blocks_row.move_to(UP * 2.0)

        # Network silhouettes
        net_a = network_silhouette("Network A", AMBER, n_layers=5)
        net_b = network_silhouette("Network B", LAVENDER, n_layers=5)
        nets = VGroup(net_a, net_b)
        nets.arrange(RIGHT, buff=2.5)
        nets.move_to(DOWN * 1.5)

        self.play(
            LaggedStart(*(FadeIn(b, shift=UP * 0.2) for b in blocks_row), lag_ratio=0.2),
            run_time=1.2,
        )
        self.play(
            FadeIn(net_a, shift=RIGHT * 0.3),
            FadeIn(net_b, shift=LEFT * 0.3),
            run_time=0.8,
        )
        self.wait(0.8)
        self.play(FadeOut(VGroup(blocks_row, nets, section)), run_time=0.4)
        # cumul ≈ 10.0s

        # ═══════════════════════════════════════════════════
        # 4. LAYOUT: PIPELINE FLOW (10.0 → 13.5s)
        # ═══════════════════════════════════════════════════
        section = pp_text("layout.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        stages = [
            ("Request", "#4DB6AC"),
            ("Candidates", POSITIVE),
            ("Ranking", AMBER),
            ("Blending", LAVENDER),
            ("Feed", TEXT_PRIMARY),
        ]
        p_blocks, p_arrows, _ = pipeline_flow(stages, spacing=2.5, icon_size=0.7)
        pipeline_group = VGroup(p_blocks, p_arrows)
        pipeline_group.move_to(UP * 2.0)

        # Edge labels
        edge_labels_text = ["fetch", "score", "blend", "serve"]
        edge_labels = VGroup()
        for i, txt in enumerate(edge_labels_text):
            lbl = pp_label(txt, font_size=12, color=TEXT_MUTED)
            lbl.next_to(p_arrows[i], UP, buff=0.06)
            edge_labels.add(lbl)

        # Vertical pipeline
        v_stages = [
            ("Source", "#4DB6AC"),
            ("Hydrator", POSITIVE),
            ("Filter", NEGATIVE),
            ("Scorer", AMBER),
            ("Selector", LAVENDER),
        ]
        v_blocks, v_arrows = pipeline_flow_vertical(v_stages, spacing=1.2, icon_size=0.6)
        v_group = VGroup(v_blocks, v_arrows)
        v_group.move_to(LEFT * 4.0 + DOWN * 1.5)

        # Fan out arrows
        fan_source = v_blocks[0].get_right()
        fan_targets = [
            RIGHT * 0 + DOWN * 0.5,
            RIGHT * 0 + DOWN * 1.3,
            RIGHT * 0 + DOWN * 2.1,
        ]
        fan_arrows = fan_out(
            fan_source + RIGHT * 0.3,
            [t + LEFT * 1.0 for t in fan_targets],
            colors=[AMBER, POSITIVE, LAVENDER],
        )

        # Draw pipeline entrance animation
        anims = draw_pipeline(p_blocks, p_arrows)
        self.play(anims[0])
        self.play(anims[1], LaggedStart(*(FadeIn(l) for l in edge_labels), lag_ratio=0.1, run_time=0.5))

        # Vertical pipeline
        v_anims = draw_pipeline(v_blocks, v_arrows, block_time=1.0, arrow_time=0.5)
        self.play(v_anims[0])
        self.play(v_anims[1])
        self.play(
            LaggedStart(*(GrowArrow(a) for a in fan_arrows), lag_ratio=0.15),
            run_time=0.6,
        )
        self.wait(0.5)
        self.play(FadeOut(VGroup(pipeline_group, edge_labels, v_group, fan_arrows, section)), run_time=0.4)
        # cumul ≈ 14.5s

        # ═══════════════════════════════════════════════════
        # 5. CURVES: TRAINING DASHBOARD (14.5 → 19.0s)
        # ═══════════════════════════════════════════════════
        section = pp_text("curves.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        axes, ax_labels = pp_axes(
            x_range=(0, 200, 50), y_range=(0, 1.0, 0.25),
            width=9.0, height=4.5,
            x_label="Epoch", y_label="Accuracy",
        )
        axes_group = VGroup(axes, ax_labels)
        axes_group.move_to(LEFT * 0.5)

        t_curve = sigmoid_curve(axes, midpoint=40, steepness=0.08, floor=0.02, ceiling=0.99, color=AMBER)
        v_curve = sigmoid_curve(axes, midpoint=120, steepness=0.04, floor=0.02, ceiling=0.88, color=LAVENDER)

        band = regime_band(axes, 50, 110, color=NEGATIVE, opacity=0.08, label="grokking gap")
        thresh = threshold_line(axes, 0.5, color=TEXT_MUTED, label="chance", dash=True)
        marker = epoch_marker(axes, 100, color=AMBER_DARK, label="now", dash=True)

        # Legend
        legend = VGroup(
            VGroup(Line(ORIGIN, RIGHT * 0.4, stroke_color=AMBER, stroke_width=3),
                   pp_label("Train", font_size=14, color=AMBER)).arrange(RIGHT, buff=0.08),
            VGroup(Line(ORIGIN, RIGHT * 0.4, stroke_color=LAVENDER, stroke_width=3),
                   pp_label("Val", font_size=14, color=LAVENDER)).arrange(RIGHT, buff=0.08),
        ).arrange(RIGHT, buff=0.5)
        legend.next_to(axes, UP, buff=0.15)

        self.play(FadeIn(axes_group), FadeIn(legend), run_time=0.6)
        self.play(trace_curve(t_curve, run_time=1.5))
        self.play(
            trace_curve(v_curve, run_time=1.5),
            FadeIn(band[0], run_time=1.5),
        )
        self.play(
            FadeIn(band[1]), FadeIn(thresh), FadeIn(marker),
            run_time=0.6,
        )
        self.wait(0.5)

        # Ghost and shrink to corner
        curves_all = VGroup(axes_group, t_curve, v_curve, band, thresh, marker, legend)
        self.play(ghost_and_shrink(curves_all, target_corner=UL, scale=0.35, opacity=0.2), run_time=0.8)
        self.remove(section)
        # cumul ≈ 19.5s

        # ═══════════════════════════════════════════════════
        # 6. ML VISUALS (19.5 → 25.0s)
        # ═══════════════════════════════════════════════════
        section = pp_text("ml_visuals.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        # Neural network
        layers, connections = neural_net(
            [4, 8, 8, 4],
            layer_spacing=1.5, neuron_radius=0.08, neuron_spacing=0.32,
            neuron_color=TEXT_PRIMARY, connection_color=STROKE_DIM, connection_opacity=0.2,
        )
        nn_group = VGroup(connections, layers)
        nn_group.move_to(LEFT * 4.0 + DOWN * 0.5)

        nn_label = pp_label("Neural Network", font_size=16, color=TEXT_SECONDARY)
        nn_label.next_to(nn_group, DOWN, buff=0.2)

        # Weight matrix
        rng = np.random.RandomState(42)
        wm_values = rng.randn(10, 14) * 1.5
        wm = weight_matrix(wm_values, cell_size=0.16)
        wm.move_to(RIGHT * 0.5 + UP * 1.0)
        wm_label = pp_label("Weight Matrix", font_size=16, color=TEXT_SECONDARY)
        wm_label.next_to(wm, DOWN, buff=0.15)

        # Embedding vector
        emb_values = rng.randn(12) * 2
        emb = embedding_vector(emb_values, cell_width=0.25, cell_height=0.18)
        emb.move_to(RIGHT * 4.5 + UP * 1.0)
        emb_label = pp_label("Embedding", font_size=14, color=TEXT_SECONDARY)
        emb_label.next_to(emb, DOWN, buff=0.1)

        # Token row + attention arcs
        tokens = ["[CLS]", "the", "cat", "sat", "on", "mat"]
        tok_colors = ["#4DB6AC", AMBER_DARK, AMBER, AMBER_DARK, AMBER_DARK, AMBER]
        tok_group, tok_centers = token_row(
            tokens, colors=tok_colors, font_size=16, box_width=0.7, box_height=0.35,
        )
        tok_group.move_to(DOWN * 2.5)

        # Attention arcs from "cat" to other tokens
        arcs = VGroup()
        weights = [0.1, 0.3, 1.0, 0.6, 0.2, 0.8]
        for i, w in enumerate(weights):
            if i == 2:
                continue  # skip self
            if w > 0.15:
                arc = attention_arc(
                    tok_centers[2] + UP * 0.2, tok_centers[i] + UP * 0.2,
                    weight=w, color=AMBER, arc_height=0.8,
                )
                arcs.add(arc)
        attn_label = pp_label("Attention from 'cat'", font_size=14, color=TEXT_SECONDARY)
        attn_label.next_to(tok_group, UP, buff=0.8)

        # Animate
        self.play(
            LaggedStart(*(ShowCreation(c) for c in connections), lag_ratio=0.005, run_time=0.8),
            LaggedStart(*(FadeIn(d, scale=0.5) for layer in layers for d in layer), lag_ratio=0.02, run_time=0.8),
        )
        self.play(FadeIn(nn_label), run_time=0.3)

        self.play(
            LaggedStart(*(FadeIn(c, scale=0.5) for c in wm), lag_ratio=0.005, run_time=1.0),
            LaggedStart(*(FadeIn(c, scale=0.5) for c in emb), lag_ratio=0.03, run_time=0.8),
        )
        self.play(FadeIn(wm_label), FadeIn(emb_label), run_time=0.3)

        self.play(
            LaggedStart(*(FadeIn(t, shift=UP * 0.1) for t in tok_group), lag_ratio=0.08),
            run_time=0.8,
        )
        self.play(
            FadeIn(attn_label),
            LaggedStart(*(ShowCreation(a) for a in arcs), lag_ratio=0.1),
            run_time=1.0,
        )
        self.wait(0.5)

        ml_all = VGroup(nn_group, nn_label, wm, wm_label, emb, emb_label, tok_group, arcs, attn_label)
        self.play(FadeOut(ml_all), FadeOut(section), run_time=0.4)
        # cumul ≈ 25.5s

        # ═══════════════════════════════════════════════════
        # 7. MATH VISUALS (25.5 → 31.0s)
        # ═══════════════════════════════════════════════════
        section = pp_text("math_visuals.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        # Color-coded equation (proper t2c approach)
        eq1 = Tex(
            R"s(u, c) = \sigma(u^T W c + b)",
            t2c={"u": "#4DB6AC", "W": AMBER, "c": POSITIVE, R"\sigma": LAVENDER},
            font_size=48, color=TEXT_PRIMARY,
        )
        eq1.set_backstroke(BG_DEEP, 4)
        eq1.move_to(UP * 2.5)

        # Transform machine
        machine = transform_machine(label=R"\mathcal{F}", width=1.0, height=1.2)
        machine.move_to(ORIGIN)

        # Input equation above machine
        eq_input = Tex(R"f(t)", font_size=36, color=TEXT_PRIMARY)
        eq_input.set_backstroke(BG_DEEP, 4)
        eq_input.next_to(machine, UP, buff=0.5)
        input_arrow = Arrow(eq_input.get_bottom(), machine[0].get_top(), buff=0.1, stroke_color=STROKE_DIM, stroke_width=1.5)

        # Output equation below machine
        eq_output = Tex(R"F(s)", font_size=36, color=AMBER)
        eq_output.set_backstroke(BG_DEEP, 4)
        eq_output.next_to(machine, DOWN, buff=0.5)
        output_arrow = Arrow(machine[0].get_bottom(), eq_output.get_top(), buff=0.1, stroke_color=STROKE_DIM, stroke_width=1.5)

        machine_group = VGroup(eq_input, input_arrow, machine, output_arrow, eq_output)
        machine_group.move_to(LEFT * 4.0 + DOWN * 0.5)

        # Small multiples grid
        fns = []
        for freq in np.linspace(0.5, 4.0, 20):
            f = freq
            fns.append(lambda x, f=f: np.sin(f * x) * np.exp(-0.3 * abs(x)))
        smg = small_multiples_grid(
            fns, rows=4, cols=5, cell_size=0.8,
            x_range=(-4, 4), y_range=(-1.2, 1.2),
            curve_color=AMBER_LIGHT, cell_gap=0.08,
        )
        smg.move_to(RIGHT * 2.5 + DOWN * 0.5)
        smg_title = pp_label("Frequency sweep", font_size=16, color=TEXT_SECONDARY)
        smg_title.next_to(smg, UP, buff=0.15)

        self.play(Write(eq1), run_time=1.2)
        self.wait(0.3)

        self.play(
            FadeIn(machine_group, shift=UP * 0.2),
            run_time=1.0,
        )

        self.play(
            LaggedStart(*(FadeIn(c, scale=0.7) for c in smg), lag_ratio=0.03),
            FadeIn(smg_title),
            run_time=1.5,
        )
        self.wait(0.8)

        math_all = VGroup(eq1, machine_group, smg, smg_title)
        self.play(FadeOut(math_all), FadeOut(section), run_time=0.4)
        # cumul ≈ 31.0s

        # ═══════════════════════════════════════════════════
        # 8. SURFACES + GD PATH (31.0 → 36.0s)
        # ═══════════════════════════════════════════════════
        section = pp_text("surfaces.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        def rastrigin(x, y):
            return (x ** 2 + y ** 2) - 0.4 * np.cos(3.5 * np.pi * x) - 0.4 * np.cos(3.5 * np.pi * y) + 0.8

        landscape = loss_landscape(
            center=LEFT * 0.5, width=10.0, height=6.0, n_grid=30,
            fn=rastrigin,
            colormap=["#0a0a2e", "#1a3a5c", "#2d6a8f", "#4CAF50", AMBER, "#FF6B35", NEGATIVE],
        )

        path_pts = [
            np.array([-4.5, 2.5, 0]),
            np.array([-3.0, 1.5, 0]),
            np.array([-1.5, 0.5, 0]),
            np.array([-0.5, -0.3, 0]),
            np.array([0.0, -1.0, 0]),
        ]
        gd_path, gd_ball = gradient_descent_path(
            path_pts, color=AMBER_LIGHT, ball_color=WHITE,
            ball_radius=0.12, dash=True, num_dashes=30,
        )

        gd_label = pp_label("Gradient Descent", font_size=18, color=AMBER_LIGHT)
        gd_label.next_to(gd_ball, DOWN, buff=0.3)

        self.play(
            LaggedStart(*(ShowCreation(c) for c in landscape), lag_ratio=0.01),
            run_time=2.0,
        )
        self.play(ShowCreation(gd_path), run_time=0.5)
        self.play(
            MoveAlongPath(gd_ball, VMobject().set_points_smoothly(path_pts)),
            run_time=1.5,
        )
        self.add(gd_ball)
        self.play(FadeIn(gd_label, shift=UP * 0.1), run_time=0.3)

        add_pulse(gd_ball, amplitude=0.2, frequency=3.0)
        self.wait(1.0)
        gd_ball.clear_updaters()

        surface_all = VGroup(landscape, gd_path, gd_ball, gd_label)
        self.play(FadeOut(surface_all), FadeOut(section), run_time=0.4)
        # cumul ≈ 36.5s

        # ═══════════════════════════════════════════════════
        # 9. ANIMATIONS HELPERS (36.5 → 42.0s)
        # ═══════════════════════════════════════════════════
        section = pp_text("animations.py", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        # Animated counter
        tracker, display, cleanup = animated_counter(
            initial=0, font_size=48, color=AMBER, suffix="%",
        )
        counter_label = pp_text("Training Accuracy", font_size=22, color=TEXT_SECONDARY)
        counter_group = VGroup(counter_label, display).arrange(DOWN, buff=0.3)
        counter_group.move_to(LEFT * 4.0 + UP * 1.5)

        # Bar gauge
        gauge_group, gauge_parts = bar_gauge(width=3.0, height=0.4, accent_color=AMBER)
        gauge_group.move_to(LEFT * 4.0 + DOWN * 0.5)
        gauge_label = pp_label("Progress", font_size=16, color=TEXT_SECONDARY)
        gauge_label.next_to(gauge_group, UP, buff=0.1)

        # Cross-out demonstration
        wrong = pp_text("Capacity bottleneck?", font_size=28, color=TEXT_PRIMARY)
        wrong.move_to(RIGHT * 2.5 + UP * 1.5)

        # Ghost-and-shrink target
        correct = pp_text("Optimization dynamics", font_size=24, color=AMBER_LIGHT)
        correct.next_to(wrong, DOWN, buff=0.8)

        # Gentle bob demo
        bob_dot = Dot(radius=0.15, color=LAVENDER)
        bob_dot.move_to(RIGHT * 2.5 + DOWN * 1.5)
        bob_label = pp_label("gentle bob updater", font_size=14, color=TEXT_MUTED)
        bob_label.next_to(bob_dot, DOWN, buff=0.3)

        self.add(counter_group)
        self.play(
            tracker.animate.set_value(98.7),
            FadeIn(gauge_group), FadeIn(gauge_label),
            animate_bar_fill(gauge_parts["fill"], gauge_parts["bg"], gauge_parts["fill_width"]),
            run_time=2.0,
        )
        cleanup()

        pct = pp_text("98.7%", font_size=18, color=AMBER_LIGHT)
        pct.next_to(gauge_group, RIGHT, buff=0.15)
        self.play(FadeIn(pct), run_time=0.3)

        self.play(Write(wrong), run_time=0.6)
        cross_group, cross_anim = cross_out(wrong)
        self.play(cross_anim)
        self.play(FadeIn(correct, shift=UP * 0.15), run_time=0.6)

        self.play(FadeIn(bob_dot), FadeIn(bob_label), run_time=0.3)
        add_gentle_bob(bob_dot, amplitude=0.08, frequency=1.5)
        self.wait(1.5)
        bob_dot.clear_updaters()

        anim_all = VGroup(
            counter_group, gauge_group, gauge_label, pct,
            wrong, cross_group, correct, bob_dot, bob_label,
        )
        self.play(FadeOut(anim_all), FadeOut(section), FadeOut(curves_all), run_time=0.4)
        # cumul ≈ 42.5s

        # ═══════════════════════════════════════════════════
        # 10. SPLIT PANEL + TWO TOWER (42.5 → 47.0s)
        # ═══════════════════════════════════════════════════
        section = pp_text("layout.py — panels", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        panel, zones = split_panel(
            "Memorization", "Generalization",
            left_color=NEGATIVE, right_color=POSITIVE,
        )

        # Left side: lookup grid
        left_grid = VGroup()
        for r in range(3):
            for c in range(4):
                cell = Square(side_length=0.35)
                cell.set_stroke(AMBER_DARK, 1)
                rng_v = rng.random()
                cell.set_fill(interpolate_color(BG_SURFACE, AMBER_LIGHT, rng_v), 0.8)
                cell.shift(RIGHT * c * 0.4 + DOWN * r * 0.4)
                left_grid.add(cell)
        left_grid.move_to(zones["left_center"] + DOWN * 0.5)

        # Right side: smooth curve
        mini_axes = Axes(
            x_range=(-2, 2, 1), y_range=(-1, 1.5, 0.5),
            width=3.0, height=2.0,
            axis_config=dict(stroke_color=STROKE_DIM, stroke_width=1),
        )
        mini_axes.move_to(zones["right_center"] + DOWN * 0.5)
        smooth_curve = mini_axes.get_graph(lambda x: 0.8 * np.tanh(x), color=LAVENDER_LIGHT)
        smooth_curve.set_stroke(width=3)

        self.play(FadeIn(panel), run_time=0.5)
        self.play(
            LaggedStart(*(FadeIn(c, scale=0.5) for c in left_grid), lag_ratio=0.03, run_time=0.8),
            FadeIn(mini_axes, run_time=0.5),
        )
        self.play(ShowCreation(smooth_curve), run_time=1.0)
        self.wait(0.5)

        split_all = VGroup(panel, left_grid, mini_axes, smooth_curve)
        self.play(FadeOut(split_all), FadeOut(section), run_time=0.4)
        # cumul ≈ 46.0s

        # ═══════════════════════════════════════════════════
        # 11. COMPOSED SCENE — EVERYTHING TOGETHER (46 → 52s)
        # ═══════════════════════════════════════════════════

        # This is the payoff: a multi-panel composition like the references
        section = pp_text("composed scene", font_size=16, color=TEXT_MUTED)
        section.to_corner(UR, buff=0.3)
        self.add(section)

        # Equation at top
        final_eq = Tex(
            R"\text{score} = \sigma(u^T W c + b)",
            t2c={"u": "#4DB6AC", "W": AMBER, "c": POSITIVE, R"\sigma": LAVENDER},
            font_size=32, color=TEXT_PRIMARY,
        )
        final_eq.set_backstroke(BG_DEEP, 4)
        final_eq.to_edge(UP, buff=0.3)

        # Left: mini landscape
        mini_landscape = loss_landscape(
            center=LEFT * 4.0 + DOWN * 0.5, width=4.5, height=3.5, n_grid=18,
            fn=rastrigin,
            colormap=["#0a0a2e", "#1a3a5c", "#2d6a8f", "#4CAF50", AMBER, "#FF6B35"],
        )

        # Right top: training curves
        r_axes, r_labels = pp_axes(
            x_range=(0, 200, 50), y_range=(0, 1.0, 0.25),
            width=5.0, height=2.0, x_label="", y_label="",
        )
        r_axes_g = VGroup(r_axes, r_labels)
        r_axes_g.move_to(RIGHT * 3.0 + UP * 1.2)
        r_train = sigmoid_curve(r_axes, midpoint=40, steepness=0.08, color=AMBER, stroke_width=2)
        r_val = sigmoid_curve(r_axes, midpoint=120, steepness=0.04, ceiling=0.88, color=LAVENDER, stroke_width=2)

        # Right bottom: weight matrix
        final_wm = weight_matrix(rng.randn(8, 12) * 1.5, cell_size=0.14)
        final_wm.move_to(RIGHT * 3.0 + DOWN * 2.0)

        # Bottom center: token row
        final_tok, final_centers = token_row(
            ["user", "liked", "post", "by", "author"],
            colors=["#4DB6AC", AMBER_DARK, AMBER, AMBER_DARK, POSITIVE],
            font_size=14, box_width=0.65, box_height=0.3,
        )
        final_tok.move_to(DOWN * 3.3)

        self.play(
            Write(final_eq),
            LaggedStart(*(ShowCreation(c) for c in mini_landscape), lag_ratio=0.01, run_time=1.5),
            FadeIn(r_axes_g),
            run_time=1.5,
        )
        self.play(
            trace_curve(r_train, run_time=1.0),
            trace_curve(r_val, run_time=1.0),
            LaggedStart(*(FadeIn(c, scale=0.5) for c in final_wm), lag_ratio=0.005, run_time=1.0),
            run_time=1.0,
        )
        self.play(
            LaggedStart(*(FadeIn(t, shift=UP * 0.05) for t in final_tok), lag_ratio=0.1),
            run_time=0.8,
        )

        # Add liveness
        add_stroke_pulse(r_train, min_width=1.5, max_width=3.0, frequency=2.0)
        self.wait(2.5)
        r_train.clear_updaters()

        self.wait(0.5)
        # cumul ≈ 52.5s
