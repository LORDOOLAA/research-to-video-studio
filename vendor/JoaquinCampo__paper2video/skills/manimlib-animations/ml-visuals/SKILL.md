# ML Visual Vocabulary

Reusable visual patterns for machine learning diagrams, extracted from 3b1b's actual `_2024/transformers/` production code. These are the building blocks for creating 3b1b-quality ML animations.

---

## Pattern 1: Neural Network Layer (Dots + Connections)

The signature 3b1b neural network: vertical columns of dots with connecting lines between layers.

### Basic Construction

```python
import random
import itertools as it

class NeuralNetworkDemo(Scene):
    def construct(self):
        # Build layers as vertical dot columns
        layer_sizes = [6, 12, 6]
        neuron_radius = 0.1
        layers = VGroup(*(
            Dot(radius=neuron_radius).get_grid(n, 1, v_buff_ratio=1.0)
            for n in layer_sizes
        ))
        layers.arrange(RIGHT, buff=7.0 * layers[0].get_width())

        # Style neurons: white stroke, random fill opacity
        for layer in layers:
            for dot in layer:
                dot.set_stroke(WHITE, 1)
                dot.set_fill(WHITE, random.random())

        # Connection lines between all neuron pairs in adjacent layers
        lines = VGroup(*(
            VGroup(*(
                Line(
                    n1.get_center(), n2.get_center(),
                    buff=n1.get_width() / 2,
                )
                for n1, n2 in it.product(l1, l2)
            ))
            for l1, l2 in zip(layers, layers[1:])
        ))

        # Style connections: color encodes sign, width encodes magnitude
        for group in lines:
            for line in group:
                line.set_stroke(
                    color=value_to_color(random.uniform(-10, 10)),
                    width=2.0 * random.random() ** 2,
                )

        network = VGroup(layers, lines)
        self.add(network)
```

### Compact Network Icon (for architecture diagrams)

```python
def make_mlp_icon(height=3.0, dot_buff=0.15, layer_buff=1.5, layer0_size=5):
    """Small neural network icon for embedding in architecture diagrams."""
    layers = VGroup(
        Dot().get_grid(layer0_size, 1, buff=dot_buff),
        Dot().get_grid(2 * layer0_size, 1, buff=dot_buff),
        Dot().get_grid(layer0_size, 1, buff=dot_buff),
    )
    layers.set_height(height)
    layers.arrange(RIGHT, buff=layer_buff)

    for layer in layers:
        for dot in layer:
            dot.set_fill(opacity=random.random())
    layers.set_stroke(WHITE, 0.5)

    lines = VGroup(*(
        Line(d1.get_center(), d2.get_center(), buff=d1.get_width() / 2)
        for l1, l2 in zip(layers, layers[1:])
        for d1 in l1 for d2 in l2
    ))
    for line in lines:
        line.set_stroke(
            color=value_to_color(random.uniform(-10, 10)),
            width=3 * random.random() ** 3,
        )

    return VGroup(layers, lines)
```

### Standalone Connection Utility

```python
def get_network_connections(layer1, layer2, max_width=2.0, opacity_exp=1.0):
    """Lines between two layers of dots, styled by random weights."""
    radius = layer1[0].get_width() / 2
    return VGroup(*(
        Line(n1.get_center(), n2.get_center(), buff=radius).set_stroke(
            color=value_to_color(random.uniform(-10, 10)),
            width=max_width * random.random(),
            opacity=random.random() ** opacity_exp,
        )
        for n1 in layer1 for n2 in layer2
    ))
```

---

## Pattern 2: Weight Matrix (Color-Coded Cells)

Numeric matrices where cell color encodes value magnitude and sign.

### Using DecimalMatrix

```python
class WeightMatrixDemo(Scene):
    def construct(self):
        # Create matrix with random values
        import numpy as np
        values = np.random.uniform(-5, 5, (6, 8))

        matrix = DecimalMatrix(
            values,
            num_decimal_places=1,
            element_to_mobject_config=dict(include_sign=True),
        )

        # Color each entry by its value
        for entry in matrix.get_entries():
            val = entry.get_value()
            entry.set_fill(color=value_to_color(
                val,
                low_positive_color=BLUE_E,
                high_positive_color=BLUE_B,
                low_negative_color=RED_E,
                high_negative_color=RED_B,
                min_value=0, max_value=5,
            ))

        matrix.set_height(FRAME_HEIGHT * 0.6)
        self.add(matrix)
```

### Animating Matrix Value Changes

```python
# Smoothly randomize all matrix entries
for entry in matrix.get_entries():
    entry.target_value = random.uniform(-5, 5)

self.play(*(
    ChangeDecimalToValue(entry, entry.target_value)
    for entry in matrix.get_entries()
), run_time=2)

# Then recolor
for entry in matrix.get_entries():
    entry.set_fill(color=value_to_color(entry.get_value()))
```

---

## Pattern 3: Embedding Vector (Single Column)

The fundamental building block — a single column vector with color-coded numeric values.

```python
def make_embedding(length=7, value_range=(-9.9, 9.9)):
    """Single column vector, values colored grey-to-white by magnitude."""
    import numpy as np
    values = np.random.uniform(*value_range, (length, 1))

    emb = DecimalMatrix(
        values,
        num_decimal_places=1,
        element_to_mobject_config=dict(include_sign=True),
        bracket_h_buff=0.1,
    )

    for entry in emb.get_entries():
        alpha = abs(entry.get_value()) / value_range[1]
        entry.set_fill(color=interpolate_color(GREY_C, WHITE, alpha))

    return emb
```

### Array of Embeddings (Token Sequence)

```python
def make_embedding_array(n_tokens=6, emb_dim=8, height=4.0):
    """Row of embedding column vectors with shared brackets."""
    embeddings = VGroup(*(
        make_embedding(length=emb_dim)
        for _ in range(n_tokens)
    ))
    embeddings.set_height(height)
    buff = 0.4 * embeddings[0].get_width()
    embeddings.arrange(RIGHT, buff=buff)
    embeddings.set_backstroke(BLACK, 3)
    return embeddings
```

---

## Pattern 4: Architecture Block (Titled Container)

### 2D Titled Box (for flat diagrams)

```python
def make_titled_box(
    title_text,
    color=GREY_D,
    font_size=36,
    width=None,
    height=None,
    x_pad=0.5,
    y_pad=0.5,
    fill_opacity=0.15,
    stroke_width=2,
):
    """Rounded rect container with a label, as seen in 3b1b architecture diagrams."""
    title = Text(title_text, font_size=font_size)
    title.set_backstroke(BLACK, 3)

    box_w = (width or title.get_width()) + x_pad
    box_h = (height or title.get_height()) + y_pad
    box = RoundedRectangle(
        width=box_w, height=box_h,
        corner_radius=0.2,
    )
    box.set_fill(interpolate_color(BLACK, color, fill_opacity), 1)
    box.set_stroke(color, stroke_width)

    title.move_to(box)
    result = VGroup(box, title)
    result.box = box
    result.title = title
    return result
```

Usage:

```python
attn_block = make_titled_box("ATTENTION", BLUE_D, height=3.0, fill_opacity=0.25)
mlp_block = make_titled_box("MULTILAYER PERCEPTRON", TEAL_D, height=3.0)
embed_block = make_titled_box("EMBED", GREY_D, font_size=30)
```

### 3D Architecture Block (for transformer stack diagrams)

```python
def make_3d_block(
    title_text,
    width=5.0, height=3.0, depth=2.0,
    color=GREY_E,
    opacity=0.75,
    title_font_size=72,
):
    """3D cube block as used in 3b1b's transformer architecture overviews."""
    body = Cube(color=color, opacity=opacity)
    body.deactivate_depth_test()
    body.set_shape(width, height, depth)
    body.set_shading(0.5, 0.5, 0.0)
    body.sort(lambda p: np.dot(p, [-1, 1, 1]))

    title = Text(title_text, font_size=title_font_size)
    title.set_backstroke(BLACK, 5)
    title.next_to(body, UP, buff=0.1)

    block = Group(body, title)
    block.body = body
    block.title = title
    return block
```

### Putting Content Inside a Block

```python
# Create block, then put an icon inside it
attn_block = make_titled_box("ATTENTION", BLUE_D, width=4, height=3, fill_opacity=0.2)

# Attention icon: grid of dots with varying opacity
attn_icon = Dot().get_grid(8, 8)
attn_icon.set_height(attn_block.box.get_height() * 0.7)
for dot in attn_icon:
    dot.set_fill(opacity=random.random() ** 5)
attn_icon.move_to(attn_block.box)
attn_icon.shift(DOWN * 0.2)  # Below title

attn_block.add(attn_icon)
```

---

## Pattern 5: Pipeline Flow Diagram

Left-to-right arrow-connected component diagram, as seen in every 3b1b architecture overview.

```python
class PipelineDemo(Scene):
    def construct(self):
        # Components
        input_block = make_titled_box("INPUT", GREY_D, font_size=30, width=2, height=2)
        embed_block = make_titled_box("EMBED", GOLD_D, font_size=30, width=2, height=2)
        attn_block = make_titled_box("ATTENTION", BLUE_D, font_size=28, width=3, height=2.5)
        mlp_block = make_titled_box("MLP", TEAL_D, font_size=30, width=2.5, height=2.5)
        output_block = make_titled_box("OUTPUT", GREEN_D, font_size=30, width=2, height=2)

        # Layout
        pipeline = VGroup(input_block, embed_block, attn_block, mlp_block, output_block)
        pipeline.arrange(RIGHT, buff=1.0)

        # Arrows between blocks
        arrows = VGroup()
        for a, b in zip(pipeline[:-1], pipeline[1:]):
            arr = Arrow(
                a.get_right(), b.get_left(),
                buff=0.15,
                stroke_width=3,
                color=GREY_B,
            )
            arrows.add(arr)

        # Animate progressively
        self.play(DrawBorderThenFill(input_block))
        for arrow, block in zip(arrows, pipeline[1:]):
            self.play(
                GrowArrow(arrow),
                DrawBorderThenFill(block),
                run_time=0.8,
            )
        self.wait()
```

---

## Pattern 6: Attention Arc Animation

The flowing arc animation showing information flow between tokens — 3b1b's signature attention visualization.

```python
def make_attention_arcs(
    target,
    sources,
    direction=UP,
    hue_range=(0.1, 0.3),
    min_stroke_width=0,
    max_stroke_width=5,
    path_arc_angle=PI / 2,
    strengths=None,
):
    """Create arc lines from sources to target, styled by attention weight."""
    if strengths is None:
        strengths = np.random.random(len(sources)) ** 2

    arcs = VGroup()
    for source, strength in zip(sources, strengths):
        sign = direction[1] * (-1) ** int(source.get_x() < target.get_x())
        arc = Line(
            source.get_edge_center(direction),
            target.get_edge_center(direction),
            path_arc=sign * path_arc_angle,
            stroke_color=random_bright_color(hue_range=hue_range),
            stroke_width=interpolate(min_stroke_width, max_stroke_width, strength),
        )
        arcs.add(arc)
    arcs.shuffle()
    return arcs


def play_attention_flow(scene, target, sources, run_time=3, **kwargs):
    """Animate attention arcs as flowing pulses."""
    arcs = make_attention_arcs(target, sources, **kwargs)
    lag_ratio = 0.5 / max(len(arcs), 1)
    scene.play(
        LaggedStart(
            *(VShowPassingFlash(arc, time_width=2) for arc in arcs),
            lag_ratio=lag_ratio,
        ),
        run_time=run_time,
    )
```

Usage:

```python
# Token rectangles
tokens = VGroup(*(
    Text(word, font_size=24) for word in ["The", "cat", "sat", "on", "the", "mat"]
))
tokens.arrange(RIGHT, buff=0.5)
self.add(tokens)

# Show attention from "sat" to all other tokens
play_attention_flow(self, target=tokens[2], sources=[tokens[i] for i in [0,1,3,4,5]])
```

---

## Pattern 7: Dot Matrix (Input Representation)

Grids of filled/unfilled circles representing binary or ternary input data — as seen in the input layer of 3b1b's architecture diagrams.

```python
def make_dot_matrix(n_rows, n_cols, height=4.0, filled_prob=0.3):
    """Grid of dots with random fill, representing input data."""
    dots = VGroup()
    for r in range(n_rows):
        for c in range(n_cols):
            dot = Dot(radius=0.08)
            dot.set_stroke(GREY_A, 1)
            if random.random() < filled_prob:
                dot.set_fill(WHITE, 0.9)
            else:
                dot.set_fill(WHITE, 0.1)
            dots.add(dot)
    dots.arrange_in_grid(n_rows, n_cols, h_buff=0.25, v_buff=0.25)
    dots.set_height(height)
    return dots
```

With dimension brackets:

```python
dot_grid = make_dot_matrix(10, 3, height=4.0)

# Add brackets and dimension label
brace_right = Brace(dot_grid, RIGHT, buff=0.15)
dim_label = brace_right.get_tex("10")
dim_label.set_color(YELLOW)

brace_bottom = Brace(dot_grid, DOWN, buff=0.15)
col_label = brace_bottom.get_tex("3")

# Container box
box = SurroundingRectangle(dot_grid, buff=0.2, corner_radius=0.15)
box.set_stroke(GREY_B, 1.5)
box.set_fill(BLACK, 0.8)

input_block = VGroup(box, dot_grid, brace_right, dim_label, brace_bottom, col_label)
```

---

## Pattern 8: Token Rectangles

Colored rectangles behind text tokens, each with a distinct hue.

```python
def make_token_rects(text_mobject, hue_range=(0.5, 0.6), h_buff=0.05, v_buff=0.1):
    """Create colored background rectangles for each submobject (word/token)."""
    rects = VGroup()
    height = text_mobject.get_height() + 2 * v_buff
    for piece in text_mobject:
        fill = random_bright_color(hue_range=hue_range)
        rect = Rectangle(
            width=piece.get_width() + 2 * h_buff,
            height=height,
            fill_color=fill,
            fill_opacity=0.15,
            stroke_color=fill,
            stroke_width=1,
        )
        rect.move_to(piece)
        rects.add(rect)
    return rects
```

---

## Pattern 9: Training Curves

Clean accuracy/loss plots with the 3b1b aesthetic.

```python
class TrainingCurvesDemo(Scene):
    def construct(self):
        axes = Axes(
            x_range=[0, 10000, 2000],
            y_range=[0, 1.05, 0.2],
            width=10,
            height=5,
            axis_config={"include_tip": False, "stroke_color": GREY_A, "stroke_width": 1},
        )
        axes.add_coordinate_labels(
            x_values=[0, 2000, 4000, 6000, 8000, 10000],
            y_values=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            font_size=20,
        )

        x_label = Text("TRAINING STEPS", font_size=24, color=GREY_A)
        x_label.next_to(axes.x_axis, DOWN, buff=0.5)
        y_label = Text("ACCURACY", font_size=24, color=GREY_A)
        y_label.next_to(axes.y_axis, LEFT, buff=0.4)
        y_label.rotate(PI / 2)

        # Training curve (fast rise)
        train_graph = axes.get_graph(
            lambda x: 1.0 / (1 + np.exp(-0.03 * (x - 200))),
            color=BLUE_C,
            stroke_width=3,
        )

        # Testing curve (delayed rise = grokking)
        test_graph = axes.get_graph(
            lambda x: 1.0 / (1 + np.exp(-0.003 * (x - 6000))),
            color=YELLOW_D,
            stroke_width=3,
        )

        # Legend
        train_legend = VGroup(
            Line(ORIGIN, RIGHT * 0.5, color=BLUE_C, stroke_width=3),
            Text("TRAINING", font_size=18, color=BLUE_C),
        ).arrange(RIGHT, buff=0.15)
        test_legend = VGroup(
            Line(ORIGIN, RIGHT * 0.5, color=YELLOW_D, stroke_width=3),
            Text("TESTING", font_size=18, color=YELLOW_D),
        ).arrange(RIGHT, buff=0.15)
        legend = VGroup(train_legend, test_legend).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        legend_bg = SurroundingRectangle(legend, buff=0.15, fill_color=BLACK, fill_opacity=0.8)
        legend_bg.set_stroke(GREY_B, 1)
        legend_group = VGroup(legend_bg, legend)
        legend_group.to_corner(DR, buff=0.5)

        self.add(axes, x_label, y_label)
        self.play(ShowCreation(train_graph), run_time=3)
        self.play(ShowCreation(test_graph), run_time=3)
        self.play(FadeIn(legend_group))
        self.wait()
```

---

## Pattern 10: Scatter Plot Grid

Multiple small scatter plots arranged in a grid, showing neuron activations across layers (as in the neural network training visualization screenshot).

```python
def make_scatter_plot(points_by_class, size=1.5, dot_radius=0.03):
    """Small scatter plot with colored point clouds."""
    # Create axes
    axes = Axes(
        x_range=[-3, 3], y_range=[-3, 3],
        width=size, height=size,
        axis_config={"stroke_width": 0.5, "stroke_color": GREY_D, "include_tip": False},
    )

    dots = VGroup()
    class_colors = [YELLOW, BLUE_C, TEAL_C, PURPLE_B]
    for i, points in enumerate(points_by_class):
        color = class_colors[i % len(class_colors)]
        for x, y in points:
            dot = Dot(axes.c2p(x, y), radius=dot_radius)
            dot.set_fill(color, 0.8)
            dot.set_stroke(width=0)
            dots.add(dot)

    return VGroup(axes, dots)


def make_scatter_grid(n_rows, n_cols, data_func, size=1.2, buff=0.15):
    """Grid of scatter plots, e.g., one per neuron or layer."""
    plots = VGroup()
    for r in range(n_rows):
        for c in range(n_cols):
            points = data_func(r, c)
            plot = make_scatter_plot(points, size=size)
            plots.add(plot)
    plots.arrange_in_grid(n_rows, n_cols, h_buff=buff, v_buff=buff)
    return plots
```

---

## Pattern 11: Waveform Outputs

Function plots as network outputs, showing different learned basis functions.

```python
def make_waveform(func, width=2.5, height=1.0, color=WHITE, n_points=200):
    """Small waveform plot for output visualization."""
    axes = Axes(
        x_range=[0, 2 * PI], y_range=[-1.2, 1.2],
        width=width, height=height,
        axis_config={"stroke_width": 0, "include_tip": False},
    )
    graph = axes.get_graph(func, color=color, stroke_width=2)
    return VGroup(axes, graph)


# Usage: stack of output waveforms
waveforms = VGroup(*(
    make_waveform(lambda x, k=k: np.sin(k * x), color=WHITE)
    for k in [1, 2, 3, 5, 8]
))
waveforms.arrange(DOWN, buff=0.2)
```

---

## Composing These Patterns

The screenshots show these patterns composed together. A typical architecture diagram:

```python
# Left: Input dot matrix with brackets
input_grid = make_dot_matrix(10, 3)
input_label = Text("114 × 3", font_size=20, color=YELLOW)
input_box = SurroundingRectangle(input_grid, buff=0.2, corner_radius=0.15)
input_box.set_stroke(GREY_B, 1.5)

# Center-left: Embed block
embed_block = make_titled_box("EMBED", GREY_D, width=2, height=3)

# Center: Attention block with internal icon
attn_block = make_titled_box("ATTENTION", BLUE_D, width=3.5, height=4, fill_opacity=0.2)
attn_icon = # ... (mini attention visualization inside)

# Center-right: MLP block with network icon
mlp_block = make_titled_box("MULTILAYER PERCEPTRON", TEAL_D, width=3.5, height=4)
mlp_icon = make_mlp_icon(height=3.0)
mlp_icon.move_to(mlp_block.box).shift(DOWN * 0.3)

# Right: Output waveforms
outputs = make_waveform_stack(...)

# Connect with arrows
# Animate progressively left-to-right
```
