from manimlib import *
import numpy as np


class Seg30_c1_s2(Scene):
    """
    Concept-intro: roadmap decomposition of the grokking investigation
    with a misconception-busting 'danger zone' reveal.
    Inherits end-state from Seg20_c1_s1 (axes, curves, gap brace, grok title).
    Target duration: 22.720 s
    """

    def construct(self):
        # ── palette ─────────────────────────────────────────────
        TRAIN_COLOR = BLUE_C
        TEST_COLOR = YELLOW
        GAP_COLOR = RED_C
        AXIS_COLOR = GREY_A
        AMBER = "#F59E0B"
        STAMP_GOLD = "#EAB308"
        CRACK_COLOR = RED_E

        self.camera.background_rgba = [0, 0, 0, 1]

        # ── Rebuild end-state of c1-s1 ──────────────────────────
        axes = Axes(
            x_range=(0, 100, 20),
            y_range=(0, 1.1, 0.2),
            width=11,
            height=5,
            axis_config=dict(stroke_color=AXIS_COLOR, stroke_width=2),
        )
        axes.shift(DOWN * 0.4)

        x_label = Text("Epoch", font_size=24, color=GREY_B)
        x_label.next_to(axes.x_axis, DOWN, buff=0.35)
        y_label = Text("Loss", font_size=24, color=GREY_B)
        y_label.next_to(axes.y_axis, LEFT, buff=0.35).shift(UP * 0.5)

        def train_loss(x):
            return np.clip(np.exp(-0.35 * x), 0.02, 1.0)

        def test_loss(x):
            return 0.9 / (1.0 + np.exp(0.4 * (x - 80))) + 0.05

        train_graph = axes.get_graph(train_loss, x_range=(0, 100), color=TRAIN_COLOR)
        train_graph.set_stroke(width=3)
        train_label = Text("train", font_size=22, color=TRAIN_COLOR)
        train_label.set_backstroke(BLACK, 4)
        train_label.next_to(axes.c2p(25, train_loss(25)), UP, buff=0.2)

        test_graph = axes.get_graph(test_loss, x_range=(0, 100), color=TEST_COLOR)
        test_graph.set_stroke(width=3)
        test_label = Text("test", font_size=22, color=TEST_COLOR)
        test_label.set_backstroke(BLACK, 4)
        test_label.next_to(axes.c2p(100, test_loss(100)), RIGHT, buff=0.15)

        gap_brace = Brace(
            Line(axes.c2p(15, 0), axes.c2p(75, 0)), DOWN, buff=0.1, color=GAP_COLOR
        )
        grok_title = Text("GROKKING", font_size=40, color=WHITE)
        grok_title.set_backstroke(BLACK, 5)
        grok_title.next_to(gap_brace, DOWN, buff=0.12)

        # Place everything matching end-of-s1 camera (scaled 0.92, centered axes.c2p(50,0.45))
        timeline_group = VGroup(
            axes, x_label, y_label, train_graph, train_label,
            test_graph, test_label, gap_brace, grok_title,
        )
        self.frame.scale(0.92).move_to(axes.c2p(50, 0.45))
        self.add(timeline_group)

        # ── BEAT 1 | Pan camera right, shrink timeline to left (0→4.5 s) ──
        self.play(
            self.frame.animate.scale(1 / 0.92).move_to(ORIGIN),
            run_time=1.2,
        )
        self.play(
            timeline_group.animate.scale(0.42).to_edge(LEFT, buff=0.4).shift(UP * 0.6),
            run_time=1.8,
        )
        self.wait(0.5)
        # cumulative ≈ 3.5 s

        # ── BEAT 2 | Build roadmap nodes to the right ──────────
        roadmap_titles = [
            "Experimental\nSetup",
            "Training\nCurves",
            "Data Fraction\n& Regularization",
            "Limits of\nExplanation",
        ]
        roadmap_icons = [
            "⚗",   # beaker
            "📈",  # chart
            "🎛",   # knobs
            "❓",  # question
        ]

        nodes = VGroup()
        for i, (title, icon) in enumerate(zip(roadmap_titles, roadmap_icons)):
            box = RoundedRectangle(
                corner_radius=0.12, width=2.2, height=1.3,
                stroke_color=BLUE_B, stroke_width=2, fill_color=BLUE_E, fill_opacity=0.25,
            )
            icon_text = Text(icon, font_size=28)
            icon_text.move_to(box.get_top() + DOWN * 0.3)
            label = Text(title, font_size=16, color=GREY_A)
            label.next_to(icon_text, DOWN, buff=0.12)
            node = VGroup(box, icon_text, label)
            nodes.add(node)

        # Arrange in 2x2 grid to the right of the shrunken timeline
        nodes.arrange_in_grid(rows=2, cols=2, buff=0.3)
        nodes.set_height(4.2)
        nodes.next_to(timeline_group, RIGHT, buff=0.8)
        nodes.shift(DOWN * 0.15)

        # Connecting arrows between nodes (sequential flow)
        arrows = VGroup()
        order = [0, 1, 2, 3]
        for j in range(len(order) - 1):
            a = nodes[order[j]]
            b = nodes[order[j + 1]]
            arr = Arrow(
                a.get_right() if j == 0 else a.get_bottom(),
                b.get_left() if j == 0 else b.get_top(),
                buff=0.08, stroke_width=2, color=GREY_B,
            )
            # For the 2x2 grid, route arrows sensibly
            if j == 0:
                arr = Arrow(a.get_right(), b.get_left(), buff=0.08, stroke_width=2, color=GREY_B)
            elif j == 1:
                arr = Arrow(a.get_bottom(), nodes[order[j + 1]].get_top(), buff=0.08, stroke_width=2, color=GREY_B)
            elif j == 2:
                arr = Arrow(a.get_left(), b.get_right(), buff=0.08, stroke_width=2, color=GREY_B)
            arrows.add(arr)

        # Staggered FadeIn of roadmap nodes + arrows
        self.play(
            LaggedStart(
                *[FadeIn(n, shift=UP * 0.2) for n in nodes],
                lag_ratio=0.25,
            ),
            run_time=2.8,
        )
        self.play(
            LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.3),
            run_time=1.2,
        )
        self.wait(0.5)
        # cumulative ≈ 8.0 s

        # ── BEAT 3 | Highlight node 1, then zoom to "DANGER ZONE" ──
        # Pulse first node
        self.play(
            nodes[0][0].animate.set_stroke(color=WHITE, width=3),
            run_time=0.5,
        )
        self.play(
            nodes[0][0].animate.set_stroke(color=BLUE_B, width=2),
            run_time=0.5,
        )

        # Camera zooms into the shrunken timeline for the danger-zone reveal
        self.play(
            self.frame.animate.scale(0.55).move_to(
                timeline_group.get_center() + RIGHT * 0.3
            ),
            run_time=1.5,
        )
        # cumulative ≈ 10.5 s

        # ── BEAT 4 | Danger-zone amber band on plateau ──────────
        # The plateau region: train≈0 but test still high (epochs 15-75)
        # Build a translucent amber rectangle over the plateau
        plateau_left = axes.c2p(15, 0)
        plateau_right = axes.c2p(75, 1.0)

        # Need to account for the group's scaling/position
        danger_zone = Rectangle(
            width=abs(plateau_right[0] - plateau_left[0]),
            height=abs(plateau_right[1] - plateau_left[1]),
            fill_color=AMBER,
            fill_opacity=0.15,
            stroke_color=AMBER,
            stroke_width=1.5,
        )
        danger_zone.move_to(
            (np.array(plateau_left) + np.array(plateau_right)) / 2
        )
        # Match the group's transform
        danger_zone.match_width(
            Line(
                timeline_group.get_left() + RIGHT * 0.6,
                timeline_group.get_right() - RIGHT * 0.1,
            ),
            stretch=True,
        )
        # Simpler approach: position relative to the axes inside the group
        danger_zone = Rectangle(
            width=2.0, height=1.2,
            fill_color=AMBER, fill_opacity=0.15,
            stroke_color=AMBER, stroke_width=1.5,
        )
        # Place at center of the shrunken timeline group
        danger_zone.move_to(timeline_group.get_center() + RIGHT * 0.15 + UP * 0.1)

        dz_label = Text("DANGER ZONE", font_size=14, color=AMBER, weight=BOLD)
        dz_label.set_backstroke(BLACK, 4)
        dz_label.next_to(danger_zone, UP, buff=0.06)

        self.play(
            GrowFromEdge(danger_zone, LEFT),
            run_time=1.5,
        )
        self.play(
            FadeIn(dz_label, shift=DOWN * 0.08),
            run_time=0.7,
        )
        self.wait(0.5)
        # cumulative ≈ 13.2 s

        # ── BEAT 5 | 100% stamp slams down, then cracks ────────
        stamp_group = VGroup()
        stamp_bg = RoundedRectangle(
            corner_radius=0.06, width=1.1, height=0.55,
            fill_color=STAMP_GOLD, fill_opacity=0.9,
            stroke_color=STAMP_GOLD, stroke_width=2,
        )
        stamp_text = Text("100 %", font_size=22, color=BLACK, weight=BOLD)
        stamp_text.move_to(stamp_bg)
        stamp_group.add(stamp_bg, stamp_text)
        stamp_group.move_to(danger_zone.get_center())
        stamp_group.scale(2.0)  # start big for slam

        # Slam animation: scale down from 2x with a bounce feel
        self.play(
            FadeIn(stamp_group, scale=2.0),
            run_time=0.6,
        )
        self.play(
            stamp_group.animate.scale(0.5),
            run_time=0.3,
        )
        self.play(
            stamp_group.animate.scale(1.15),
            run_time=0.15,
        )
        self.play(
            stamp_group.animate.scale(1 / 1.15),
            run_time=0.15,
        )
        self.wait(0.8)
        # cumulative ≈ 15.2 s

        # Cracks growing across the stamp
        crack_lines = VGroup()
        stamp_center = stamp_group.get_center()
        crack_endpoints = [
            (stamp_center, stamp_center + np.array([0.45, 0.25, 0])),
            (stamp_center, stamp_center + np.array([-0.35, 0.3, 0])),
            (stamp_center + np.array([0.05, -0.02, 0]),
             stamp_center + np.array([0.3, -0.28, 0])),
            (stamp_center + np.array([-0.05, 0.02, 0]),
             stamp_center + np.array([-0.4, -0.2, 0])),
        ]
        for start, end in crack_endpoints:
            # Add slight zigzag
            mid = (start + end) / 2 + np.array([
                np.random.uniform(-0.05, 0.05),
                np.random.uniform(-0.05, 0.05),
                0,
            ])
            crack = VMobject(stroke_color=CRACK_COLOR, stroke_width=2)
            crack.set_points_as_corners([start, mid, end])
            crack_lines.add(crack)

        self.play(
            LaggedStart(
                *[ShowCreation(c) for c in crack_lines],
                lag_ratio=0.2,
            ),
            run_time=1.8,
        )

        # Stamp fades to broken state
        self.play(
            stamp_group.animate.set_opacity(0.4),
            run_time=0.8,
        )
        self.wait(0.5)
        # cumulative ≈ 18.3 s

        # ── BEAT 6 | Pull back to full roadmap view ─────────────
        self.play(
            self.frame.animate.scale(1 / 0.55).move_to(ORIGIN),
            run_time=1.5,
        )

        # Highlight all four nodes sequentially with a sweep
        highlight_rect = SurroundingRectangle(
            nodes[0], buff=0.08, color=WHITE, stroke_width=2
        )
        self.play(ShowCreation(highlight_rect), run_time=0.5)
        for idx in [1, 2, 3]:
            target_rect = SurroundingRectangle(
                nodes[idx], buff=0.08, color=WHITE, stroke_width=2
            )
            self.play(
                Transform(highlight_rect, target_rect),
                run_time=0.5,
            )
        self.play(
            FadeOut(highlight_rect),
            run_time=0.4,
        )
        # cumulative ≈ 22.2 s

        # ── Hold for transition ─────────────────────────────────
        self.wait(0.52)
        # cumulative ≈ 22.72 s
