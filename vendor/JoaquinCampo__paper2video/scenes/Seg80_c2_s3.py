from manimlib import *
import numpy as np


class Seg80_c2_s3(Scene):
    """Compact transformer schematic alongside an extended training-timeline
    ruler.  The spatial scale contrast makes the patience requirement for
    grokking visually self-evident.

    Target duration: 22.955 s
    """

    # ── colour language (c2 chapter) ──
    LAYER_COLOR   = BLUE_C
    HEAD_COLOR    = GREEN_B
    DIM_COLOR     = YELLOW
    PARAM_COLOR   = TEAL_B
    TIMELINE_COLOR = RED_C
    LABEL_COLOR   = GREY_A

    # ── timing budget  (total = 22.955 s) ──
    T_ANCHOR      = 1.5    # microscope shrink to corner
    T_LAYERS      = 2.8    # two decoder blocks grow in
    T_HEADS       = 2.2    # four attention heads appear
    T_DIM_LABEL   = 1.5    # dimension "128" annotation
    T_PARAM_BAR   = 3.0    # parameter count bar + counter
    T_HOLD_ARCH   = 1.0    # hold on architecture
    T_RULER_DRAW  = 3.0    # training timeline ruler extends
    T_MARKS       = 2.0    # epoch markers + warmup region
    T_SCALE_COMP  = 2.5    # camera zoom to show contrast
    T_HOLD_END    = 1.955  # final hold
    T_EXIT        = 1.5    # fade out for c2-s4

    def construct(self):
        # ── Beat 1: Continuity anchor — microscope from c2-s2 ──

        # Placeholder microscope: a simple lens icon
        lens_outer = Circle(radius=0.5, stroke_color=WHITE, stroke_width=2)
        lens_handle = Line(ORIGIN, DOWN * 0.6, stroke_color=WHITE, stroke_width=2)
        lens_handle.next_to(lens_outer, DOWN, buff=0)
        microscope = VGroup(lens_outer, lens_handle)
        microscope.center()
        self.add(microscope)

        # Shrink and park in top-right corner
        corner_pos = UP * 3.2 + RIGHT * 5.5
        corner_frame = RoundedRectangle(
            width=1.4, height=1.4, corner_radius=0.1,
            stroke_color=GREY_C, stroke_width=1,
        )
        corner_frame.move_to(corner_pos)

        self.play(
            microscope.animate.scale(0.3).move_to(corner_pos),
            FadeIn(corner_frame),
            run_time=self.T_ANCHOR,
        )
        corner_group = VGroup(microscope, corner_frame)

        # ── Beat 2: Transformer schematic — two decoder layers ──

        # Two stacked blocks representing decoder layers
        def make_layer_block(label_text):
            block = RoundedRectangle(
                width=3.5, height=1.2, corner_radius=0.15,
                stroke_color=self.LAYER_COLOR, stroke_width=2.5,
            )
            block.set_fill(self.LAYER_COLOR, opacity=0.1)
            label = Text(label_text, font_size=22, color=WHITE)
            label.set_backstroke(BLACK, 3)
            label.move_to(block)
            return VGroup(block, label)

        layer1 = make_layer_block("Decoder Layer 1")
        layer2 = make_layer_block("Decoder Layer 2")
        layers = VGroup(layer1, layer2)
        layers.arrange(UP, buff=0.35)
        layers.move_to(LEFT * 2.5 + UP * 0.5)

        self.play(
            LaggedStart(
                GrowFromCenter(layer1),
                GrowFromCenter(layer2),
                lag_ratio=0.4,
            ),
            run_time=self.T_LAYERS,
        )

        # Four attention head circles between the layers
        heads = VGroup()
        for i in range(4):
            head = Circle(
                radius=0.18, stroke_color=self.HEAD_COLOR, stroke_width=2,
            )
            head.set_fill(self.HEAD_COLOR, opacity=0.25)
            heads.add(head)
        heads.arrange(RIGHT, buff=0.25)
        heads.next_to(layers, RIGHT, buff=0.6)
        heads.align_to(layers, UP).shift(DOWN * 0.4)

        head_label = Text("4 heads", font_size=18, color=self.HEAD_COLOR)
        head_label.set_backstroke(BLACK, 3)
        head_label.next_to(heads, DOWN, buff=0.2)

        self.play(
            LaggedStart(
                *(FadeIn(h, scale=0.3) for h in heads),
                lag_ratio=0.15,
            ),
            FadeIn(head_label, shift=UP * 0.1),
            run_time=self.T_HEADS,
        )

        # Dimension annotation
        dim_label = Tex(
            R"d_{\text{model}} = 128",
            font_size=30, color=self.DIM_COLOR,
        )
        dim_label.set_backstroke(BLACK, 4)
        dim_label.next_to(layers, LEFT, buff=0.5)

        dim_arrow = Arrow(
            dim_label.get_right(), layer1[0].get_left(),
            buff=0.1, stroke_color=self.DIM_COLOR, stroke_width=1.5,
        )

        self.play(
            FadeIn(dim_label, shift=RIGHT * 0.15),
            GrowArrow(dim_arrow),
            run_time=self.T_DIM_LABEL,
        )

        # ── Beat 3: Parameter count bar ──

        bar_bg = RoundedRectangle(
            width=5.0, height=0.4, corner_radius=0.1,
            stroke_color=GREY_D, stroke_width=1,
        )
        bar_bg.set_fill(GREY_E, opacity=0.15)
        bar_bg.next_to(layers, DOWN, buff=1.0)
        bar_bg.align_to(layers, LEFT)

        bar_fill = RoundedRectangle(
            width=0.01, height=0.36, corner_radius=0.08,
            stroke_width=0,
        )
        bar_fill.set_fill(self.PARAM_COLOR, opacity=0.7)
        bar_fill.align_to(bar_bg, LEFT).shift(RIGHT * 0.02)
        bar_fill.move_to(bar_bg, aligned_edge=LEFT).shift(RIGHT * 0.02)

        param_text = Text("0", font_size=22, color=self.PARAM_COLOR)
        param_text.set_backstroke(BLACK, 3)
        param_text.next_to(bar_bg, RIGHT, buff=0.3)

        bar_title = Text("~400K non-embedding params", font_size=18, color=GREY_B)
        bar_title.set_backstroke(BLACK, 3)
        bar_title.next_to(bar_bg, UP, buff=0.15)

        self.play(FadeIn(bar_bg), FadeIn(bar_title), run_time=0.4)

        # Animate bar fill + counter
        target_fill = bar_fill.copy()
        target_fill.stretch_to_fit_width(4.96)
        target_fill.align_to(bar_bg, LEFT).shift(RIGHT * 0.02)

        counter_tracker = ValueTracker(0)

        param_text.add_updater(
            lambda m: m.become(
                Text(
                    f"{int(counter_tracker.get_value()):,}",
                    font_size=22, color=self.PARAM_COLOR,
                ).set_backstroke(BLACK, 3).next_to(bar_bg, RIGHT, buff=0.3)
            )
        )

        self.add(bar_fill, param_text)
        self.play(
            Transform(bar_fill, target_fill),
            counter_tracker.animate.set_value(400_000),
            run_time=self.T_PARAM_BAR - 0.4,
            rate_func=smooth,
        )
        param_text.clear_updaters()
        # Snap final text
        param_text.become(
            Text("~400K", font_size=22, color=self.PARAM_COLOR)
            .set_backstroke(BLACK, 3)
            .next_to(bar_bg, RIGHT, buff=0.3)
        )

        self.wait(self.T_HOLD_ARCH)

        # ── Beat 4: Training timeline ruler (right side) ──

        # Group the whole architecture schematic
        arch_group = VGroup(
            layers, heads, head_label, dim_label, dim_arrow,
            bar_bg, bar_fill, bar_title, param_text,
        )

        # Shift architecture left to make room
        self.play(
            arch_group.animate.shift(LEFT * 1.0),
            corner_group.animate.shift(LEFT * 0.5),
            run_time=0.5,
        )

        # Draw a long vertical ruler on the right
        ruler_top = UP * 3.0 + RIGHT * 4.5
        ruler_bot = DOWN * 3.0 + RIGHT * 4.5
        ruler_line = Line(
            ruler_top, ruler_bot,
            stroke_color=self.TIMELINE_COLOR, stroke_width=2.5,
        )

        ruler_label = Text("Training epochs", font_size=18, color=self.TIMELINE_COLOR)
        ruler_label.set_backstroke(BLACK, 3)
        ruler_label.rotate(PI / 2)
        ruler_label.next_to(ruler_line, RIGHT, buff=0.25)

        self.play(
            ShowCreation(ruler_line),
            FadeIn(ruler_label, shift=LEFT * 0.1),
            run_time=self.T_RULER_DRAW - 0.5,
        )

        # Epoch tick marks
        tick_labels = ["0", "10³", "10⁴", "10⁵"]
        tick_positions = [0.0, 0.2, 0.55, 1.0]
        ticks = VGroup()
        for frac, lbl in zip(tick_positions, tick_labels):
            pos = interpolate(ruler_top, ruler_bot, frac)
            tick = Line(
                pos + LEFT * 0.15, pos + RIGHT * 0.15,
                stroke_color=self.TIMELINE_COLOR, stroke_width=1.5,
            )
            txt = Text(lbl, font_size=16, color=GREY_B)
            txt.set_backstroke(BLACK, 3)
            txt.next_to(tick, LEFT, buff=0.15)
            ticks.add(VGroup(tick, txt))

        # Warmup region (top portion of ruler)
        warmup_region = Rectangle(
            width=0.5, height=ruler_line.get_height() * 0.08,
            stroke_width=0, fill_color=YELLOW, fill_opacity=0.2,
        )
        warmup_region.move_to(interpolate(ruler_top, ruler_bot, 0.04))
        warmup_region.align_to(ruler_line, LEFT).shift(LEFT * 0.1)
        warmup_label = Text("warmup", font_size=14, color=YELLOW)
        warmup_label.set_backstroke(BLACK, 3)
        warmup_label.next_to(warmup_region, LEFT, buff=0.15)

        self.play(
            LaggedStart(
                *(FadeIn(t, shift=RIGHT * 0.1) for t in ticks),
                lag_ratio=0.2,
            ),
            FadeIn(warmup_region),
            FadeIn(warmup_label, shift=RIGHT * 0.1),
            run_time=self.T_MARKS,
        )

        # ── Beat 5: Camera zoom to emphasise scale contrast ──

        # Pull back slightly to show the tiny model vs. the long timeline
        self.play(
            self.frame.animate.scale(1.05).move_to(RIGHT * 0.5),
            run_time=self.T_SCALE_COMP,
            rate_func=smooth,
        )

        self.wait(self.T_HOLD_END)

        # ── Exit ──
        self.play(
            FadeOut(VGroup(
                arch_group, corner_group, ruler_line, ruler_label,
                ticks, warmup_region, warmup_label,
            )),
            run_time=self.T_EXIT,
        )
