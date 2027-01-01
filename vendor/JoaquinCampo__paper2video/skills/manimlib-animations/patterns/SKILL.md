# Common Patterns

These are recurring animation patterns used in 3Blue1Brown videos. Understanding these idioms is essential for writing idiomatic manimlib code.

## Pattern 1: Equation Morphing with TransformMatchingStrings

The most common pattern for showing mathematical derivations.

```python
class EquationMorphing(Scene):
    def construct(self):
        eq1 = Tex("a^2 + b^2 = c^2")
        eq2 = Tex("c = \\sqrt{a^2 + b^2}")

        self.play(Write(eq1))
        self.wait()

        # TransformMatchingStrings automatically matches identical substrings
        self.play(TransformMatchingStrings(eq1, eq2, run_time=2))
        self.wait()
```

### With key_map for non-matching parts

```python
eq1 = Tex(R"\sin(\theta)")
eq2 = Tex(R"\cos(\alpha)")

self.play(TransformMatchingStrings(
    eq1, eq2,
    key_map={R"\sin": R"\cos", R"\theta": R"\alpha"},
))
```

### Isolating parts for independent control

```python
# Use multiple string args to isolate parts
eq1 = Tex("x^2", "+", "y^2", "=", "r^2")
eq2 = Tex("x^2", "+", "y^2", "=", "1")

# Each arg becomes independently selectable
self.play(Write(eq1))
self.play(TransformMatchingStrings(eq1, eq2))
```

### Coloring equations

```python
eq = Tex(
    R"E = mc^2",
    t2c={"E": YELLOW, "m": RED, "c": BLUE},
)
```

## Pattern 2: Graph Tracing with ValueTracker

Animate a dot tracing along a graph, with labels/lines that follow.

```python
class GraphTrace(Scene):
    def construct(self):
        axes = Axes(x_range=[-1, 5, 1], y_range=[-1, 10, 2])
        graph = axes.get_graph(lambda x: x**2, color=BLUE)
        axes.add_coordinate_labels()

        # ValueTracker controls the x-position
        t = ValueTracker(0)

        # Dot on the graph
        dot = always_redraw(
            lambda: Dot(axes.i2gp(t.get_value(), graph), color=YELLOW)
        )

        # Vertical dashed line from x-axis to graph
        v_line = always_redraw(
            lambda: axes.get_v_line_to_graph(t.get_value(), graph, color=YELLOW)
        )

        # Label showing coordinates
        label = always_redraw(lambda: Tex(
            f"({t.get_value():.1f}, {t.get_value()**2:.1f})",
            font_size=30,
        ).next_to(dot, UR, buff=0.1))

        self.add(axes, graph, dot, v_line, label)
        self.play(t.animate.set_value(4), run_time=5, rate_func=linear)
        self.wait()
```

## Pattern 3: Number Plane Transformation

Visualize linear or nonlinear transformations of the plane.

```python
class PlaneTransform(Scene):
    def construct(self):
        plane = NumberPlane()
        self.add(plane)
        self.wait()

        # Linear transformation
        self.play(
            ApplyMatrix([[2, 1], [0, 1]], plane),
            run_time=3,
        )
        self.wait()
```

### Nonlinear transformation

```python
class NonlinearTransform(Scene):
    def construct(self):
        plane = NumberPlane()

        # IMPORTANT: prepare for nonlinear transform first
        # This adds extra sample points so curves stay smooth
        plane.prepare_for_nonlinear_transform(num_inserted_curves=50)

        self.add(plane)
        self.wait()

        self.play(
            ApplyComplexFunction(lambda z: z**2, plane),
            run_time=4,
        )
        self.wait()
```

### With complex plane

```python
class ComplexTransform(Scene):
    def construct(self):
        plane = ComplexPlane()
        plane.add_coordinate_labels()
        plane.prepare_for_nonlinear_transform()

        self.add(plane)
        self.wait()

        # Apply z -> e^z
        self.play(
            ApplyComplexFunction(lambda z: np.exp(z), plane),
            run_time=5,
        )
```

## Pattern 4: always_redraw for Dynamic Labels/Braces

When objects should always track other moving objects, use `always_redraw`.

```python
class DynamicBrace(Scene):
    def construct(self):
        line = Line(LEFT * 3, RIGHT * 3)
        dot = Dot(LEFT * 3, color=YELLOW)

        # Brace that always matches the line segment from start to dot
        brace = always_redraw(lambda: Brace(
            Line(LEFT * 3, dot.get_center()),
            DOWN,
        ))

        # Label that always shows the distance
        label = always_redraw(lambda: DecimalNumber(
            get_norm(dot.get_center() - LEFT * 3),
            num_decimal_places=2,
        ).next_to(brace, DOWN))

        self.add(line, dot, brace, label)
        self.play(dot.animate.move_to(RIGHT * 3), run_time=4)
        self.wait()
```

### Dynamic line connecting two objects

```python
dot_a = Dot(LEFT * 2, color=RED)
dot_b = Dot(RIGHT * 2, color=BLUE)

line = always_redraw(lambda: Line(
    dot_a.get_center(), dot_b.get_center(),
    color=WHITE,
))

self.add(dot_a, dot_b, line)
self.play(
    dot_a.animate.shift(UP * 2),
    dot_b.animate.shift(DOWN * 2),
    run_time=2,
)
```

## Pattern 5: Camera Movement Choreography

Smooth camera work for 3D scenes.

```python
class CameraChoreography(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes()
        surface = axes.get_graph(lambda x, y: np.sin(x) * np.cos(y))

        self.add(axes, surface)

        # Start with a specific view
        self.frame.reorient(-30, 70)
        self.wait()

        # Smooth orbit
        self.play(self.frame.animate.reorient(30, 70), run_time=3)
        self.wait()

        # Zoom in
        self.play(self.frame.animate.set_height(4), run_time=2)
        self.wait()

        # Pan to a point of interest
        self.play(
            self.frame.animate.reorient(-60, 80).move_to(axes.c2p(2, 0, 0)),
            run_time=3,
        )
        self.wait()

        # Smooth continuous rotation
        self.frame.add_ambient_rotation(angular_speed=3 * DEG)
        self.wait(8)
        self.frame.clear_updaters()

        # Reset
        self.play(self.frame.animate.to_default_state(), run_time=2)
```

## Pattern 6: save_state / Restore

Temporarily change a mobject and restore it later.

```python
class SaveRestore(Scene):
    def construct(self):
        circle = Circle(color=BLUE)
        self.play(ShowCreation(circle))

        # Save the current state
        circle.save_state()

        # Modify it
        self.play(
            circle.animate.scale(2).set_color(RED).shift(RIGHT * 2),
            run_time=2,
        )
        self.wait()

        # Animate back to saved state
        self.play(Restore(circle), run_time=2)
        self.wait()
```

## Pattern 7: Lagged Animations on Groups

Create cascading/wave effects on groups of objects.

```python
class LaggedEffect(Scene):
    def construct(self):
        dots = VGroup(*[
            Dot(point=RIGHT * i + UP * np.sin(i), color=BLUE)
            for i in np.arange(-5, 5, 0.5)
        ])

        # Staggered fade-in
        self.play(LaggedStartMap(FadeIn, dots, shift=UP * 0.5, lag_ratio=0.05))
        self.wait()

        # Staggered indication
        self.play(LaggedStartMap(
            Indicate, dots,
            scale_factor=1.5,
            lag_ratio=0.03,
            run_time=3,
        ))
        self.wait()

        # Staggered fade-out
        self.play(LaggedStartMap(FadeOut, dots, shift=DOWN, lag_ratio=0.05))
```

## Pattern 8: Interactive Development with embed()

Use `embed()` to drop into an IPython shell for live experimentation.

```python
class Interactive(Scene):
    def construct(self):
        circle = Circle()
        self.add(circle)

        # Drop into IPython -- scene is live!
        self.embed()

        # In the IPython shell, you can type:
        # self.play(circle.animate.shift(RIGHT))
        # self.play(circle.animate.set_color(RED))
        # etc.
```

## Pattern 9: Building Up Complex Scenes Step by Step

```python
class StepByStep(Scene):
    def construct(self):
        # Step 1: Title
        title = Text("The Pythagorean Theorem", font_size=48)
        self.play(Write(title))
        self.wait()
        self.play(title.animate.to_edge(UP).scale(0.6))

        # Step 2: Draw the triangle
        triangle = Polygon(
            ORIGIN, RIGHT * 3, RIGHT * 3 + UP * 4,
            stroke_color=WHITE,
            fill_color=BLUE,
            fill_opacity=0.3,
        )
        triangle.move_to(ORIGIN)
        self.play(ShowCreation(triangle))

        # Step 3: Add labels
        a_label = Tex("a").next_to(triangle, DOWN)
        b_label = Tex("b").next_to(triangle, RIGHT)
        c_label = Tex("c").move_to(
            triangle.get_center() + normalize(UL) * 0.5
        )

        self.play(
            Write(a_label),
            Write(b_label),
            Write(c_label),
        )

        # Step 4: Show the theorem
        theorem = Tex("a^2 + b^2 = c^2", font_size=60)
        theorem.to_edge(DOWN)
        self.play(Write(theorem))
        self.wait(2)
```

## Pattern 10: Riemann Sums / Area Under Curve

```python
class RiemannSums(Scene):
    def construct(self):
        axes = Axes(x_range=[-1, 5, 1], y_range=[-1, 5, 1])
        graph = axes.get_graph(lambda x: 0.2 * x**2, color=BLUE)

        self.add(axes, graph)

        # Start with coarse rectangles
        dx_values = [1.0, 0.5, 0.25, 0.1]
        rects = axes.get_riemann_rectangles(
            graph, x_range=[0, 4], dx=dx_values[0]
        )
        self.play(ShowCreation(rects))
        self.wait()

        # Refine
        for dx in dx_values[1:]:
            new_rects = axes.get_riemann_rectangles(
                graph, x_range=[0, 4], dx=dx
            )
            self.play(Transform(rects, new_rects))
            self.wait()

        # Show area
        area = axes.get_area_under_graph(graph, x_range=[0, 4])
        self.play(FadeIn(area), FadeOut(rects))
        self.wait()
```

## Pattern 11: Tex make_number_changeable

Make parts of a Tex expression dynamically changeable.

```python
class ChangeableNumber(Scene):
    def construct(self):
        eq = Tex(R"f(2) = 4")

        # Make the "2" changeable (returns a DecimalNumber)
        input_num = eq.make_number_changeable("2")
        output_num = eq.make_number_changeable("4")

        # Link output to input squared
        output_num.add_updater(
            lambda m: m.set_value(input_num.get_value() ** 2)
        )

        self.add(eq)
        self.play(ChangeDecimalToValue(input_num, 5), run_time=3)
        self.wait()
```

## Pattern 12: Surrounding Rectangles for Highlighting

```python
class Highlighting(Scene):
    def construct(self):
        eq = Tex("a^2", "+", "b^2", "=", "c^2")
        self.play(Write(eq))

        # Highlight a part
        rect = SurroundingRectangle(eq[0], color=YELLOW)
        self.play(ShowCreation(rect))
        self.wait()

        # Move highlight to another part
        new_rect = SurroundingRectangle(eq[4], color=RED)
        self.play(Transform(rect, new_rect))
        self.wait()

        self.play(FadeOut(rect))
```

## Pattern 13: Simultaneous play with time_span

Fine-grained control over animation timing within a single `self.play()`.

```python
class TimedAnimations(Scene):
    def construct(self):
        a, b, c = [Circle(color=color) for color in [RED, GREEN, BLUE]]
        VGroup(a, b, c).arrange(RIGHT, buff=1)

        self.play(
            FadeIn(a, time_span=(0, 1)),      # t=0 to t=1
            FadeIn(b, time_span=(0.5, 1.5)),  # t=0.5 to t=1.5
            FadeIn(c, time_span=(1, 2)),      # t=1 to t=2
            run_time=2,
        )
```

## Pattern 14: Updater-based counter

```python
class Counter(Scene):
    def construct(self):
        tracker = ValueTracker(0)

        number = DecimalNumber(0, num_decimal_places=0, font_size=96)
        number.add_updater(lambda m: m.set_value(tracker.get_value()))

        self.add(number)
        self.play(tracker.animate.set_value(100), run_time=5, rate_func=linear)
        self.wait()
```

## Pattern 15: Scene state management for development

```python
class DevScene(Scene):
    def construct(self):
        # Build up scene quickly (skip animations)
        with self.temp_skip():
            self.setup_everything()

        # Now work on the part you're developing
        self.play(some_new_animation)
        self.embed()  # Drop into interactive shell

    def setup_everything(self):
        # All the setup that's already working
        self.add(Axes())
        # etc.
```

## Anti-Patterns to Avoid

### API Anti-Patterns

1. **Do NOT** use `Transform(a, b)` when you want b to remain in the scene -- use `ReplacementTransform(a, b)` or `TransformFromCopy(a, b)` instead.

2. **Do NOT** forget to `add()` mobjects before animating them with updaters -- updaters only run on mobjects in the scene.

3. **Do NOT** call `.animate` outside of `self.play()`:
   ```python
   # WRONG:
   circle.animate.shift(RIGHT)  # This does nothing!

   # RIGHT:
   self.play(circle.animate.shift(RIGHT))
   ```

4. **Do NOT** use `always_redraw` for simple position tracking -- use `add_updater` instead:
   ```python
   # Expensive (recreates entire object each frame):
   label = always_redraw(lambda: Text("Hi").next_to(dot, UP))

   # Better (just moves existing object):
   label = Text("Hi")
   label.add_updater(lambda m: m.next_to(dot, UP))
   ```

5. **Do NOT** forget `prepare_for_nonlinear_transform()` before applying nonlinear functions to NumberPlane -- the grid will look jagged without it.

### Cinematography Anti-Patterns (see cinematography/SKILL.md for full guide)

6. **Do NOT** transition between acts with `FadeOut(everything)` then `FadeIn(new_everything)`. This is a slide deck, not a 3b1b animation. Transform objects from one act into objects of the next.

7. **Do NOT** leave the scene static during waits. Add at least one updater (position tracking, ambient pulse, camera drift) to keep things alive.

8. **Do NOT** `FadeIn` lines, arrows, or paths. Use `ShowCreation` to draw them — the viewer's eye follows the drawing. Use `Write` for text and equations.

9. **Do NOT** show concepts with labeled boxes when you can show them as motion. Attention = animated arrows between tokens. Blocking = an arrow that fizzles out. Independence = lanes physically separating.

10. **Do NOT** play all animations sequentially. Use `time_span` to overlap related animations — camera moves during transforms, labels appear while objects settle.

11. **Do NOT** use small objects in the corner of the frame. Fill at least 50% of frame height with the primary visual. Use camera zoom (`self.frame.animate.set_height(...)`) to focus on details.

12. **Do NOT** skip Tex equations for technical content. For ML/engineering audiences, the formula IS the explanation. Write it, highlight parts, transform it.

13. **Do NOT** put text over colored backgrounds without `set_backstroke(BLACK, 3)`. This is the single most common styling call in 3b1b's code. Without it, text becomes unreadable.

14. **Do NOT** use the default manimlib background (`#333333`). Set `background_color: "#000000"` (pure black) to match the 3b1b look. The warm cream aesthetic comes from `GREY_A` strokes against pure black.

15. **Do NOT** use placeholder grey boxes for data. Show actual numeric values with diverging color encoding (positive=blue, negative=red via `value_to_color`). Realistic data creates visual richness.

16. **Do NOT** keep everything at full opacity. Use opacity 0.25-0.35 for context and 1.0 for the active focus area. This directs the viewer's eye without removing information.

### Overlap Anti-Patterns (PRIORITY — see cinematography/SKILL.md Principle 14)

17. **Do NOT** place text or labels without checking what's already at that position. Every `next_to()`, `move_to()`, or `to_edge()` call should consider neighboring elements. If two elements occupy the same region, one will be unreadable.

18. **Do NOT** stack more than 2-3 annotations below a diagram. Below-diagram space is limited (~1.5-2 units). If you need step labels + equations + legend + braces, use the RIGHT side or phased reveal (remove old annotations before adding new ones).

19. **Do NOT** accumulate annotations — always `FadeOut` or `FadeTransform` the previous annotation before adding the next:
   ```python
   # WRONG: both labels visible, overlapping
   self.play(FadeIn(step1_label))
   # ... later ...
   self.play(FadeIn(step2_label))  # step1 still on screen!

   # RIGHT: replace in-place
   self.play(FadeTransform(step1_label, step2_label))
   ```

20. **Do NOT** place multiple labels at the same endpoint of converging lines/curves. When curves share an endpoint or approach closely, stagger labels vertically or use leader lines.

21. **Do NOT** position annotations with absolute coordinates (`move_to(RIGHT * 3 + UP * 2)`) near other elements. Always use `next_to(reference_mob, direction, buff=...)` to guarantee non-overlap.

22. **Do NOT** forget `set_z_index()` when elements must layer correctly. Text should always render on top of shapes:
   ```python
   label.set_z_index(5)
   label.set_backstroke(BG_DEEP, 4)
   ```

23. **Do NOT** skip `BackgroundRectangle` when text must appear over grids, matrices, or dense visuals:
   ```python
   bg = BackgroundRectangle(label, fill_opacity=0.85, buff=0.12)
   bg.set_fill(BG_DEEP)
   self.add(bg, label)
   ```

## Patterns From 3b1b Source Code (from `_2024/transformers/`)

These patterns are extracted from Grant Sanderson's actual production code.

### Pattern 16: Neural Network (Dots + Connections)

See `ml-visuals/SKILL.md` Pattern 1 for the full code. Key points:
- Neurons are `Dot(radius=0.1)` arranged via `.get_grid(n, 1)`
- Layers arranged horizontally with `h_buff_ratio=7.0`
- Connections styled with `value_to_color(random.uniform(-10, 10))` for color and `max_stroke_width * random.random()**stroke_decay` for width
- Neurons: `set_stroke(WHITE, 1)` and `set_fill(WHITE, random.random())`

### Pattern 17: Architecture Flow (Pipeline Diagram)

```python
# Components as titled boxes, connected by arrows
blocks = [
    make_titled_box("EMBED", GREY_D),
    make_titled_box("ATTENTION", BLUE_D),
    make_titled_box("MLP", TEAL_D),
]
pipeline = VGroup(*blocks).arrange(RIGHT, buff=1.0)

arrows = VGroup(*(
    Arrow(a.get_right(), b.get_left(), buff=0.15, stroke_color=GREY_B)
    for a, b in zip(blocks[:-1], blocks[1:])
))

# Progressive reveal
for arrow, block in zip(arrows, blocks[1:]):
    self.play(GrowArrow(arrow), DrawBorderThenFill(block), run_time=0.8)
```

### Pattern 18: Attention Arcs (Information Flow)

```python
# Curved arcs between tokens, styled by attention weight
for source, strength in zip(sources, attention_weights):
    sign = (-1)**int(source.get_x() < target.get_x())
    arc = Line(
        source.get_top(), target.get_top(),
        path_arc=sign * PI / 2,
        stroke_color=random_bright_color(hue_range=(0.1, 0.3)),
        stroke_width=interpolate(0, 5, strength),
    )

# Animate as flowing pulses (not static lines)
self.play(LaggedStart(
    *(VShowPassingFlash(arc, time_width=2) for arc in arcs),
    lag_ratio=0.5 / len(arcs),
), run_time=3)
```

### Pattern 19: Value-to-Color Mapping

```python
# The core color mapping for any numeric visualization
color = value_to_color(
    value,
    low_positive_color=BLUE_E,   # Near zero positive
    high_positive_color=BLUE_B,  # Large positive
    low_negative_color=RED_E,    # Near zero negative
    high_negative_color=RED_B,   # Large negative
)
```

### Pattern 20: Titled Box with Internal Content

```python
# Container with label + visualization inside
box = RoundedRectangle(width=4, height=3, corner_radius=0.2)
box.set_fill(interpolate_color(BLACK, BLUE_D, 0.15), 1)
box.set_stroke(BLUE_D, 2)

title = Text("ATTENTION", font_size=30)
title.set_backstroke(BLACK, 3)
title.next_to(box.get_top(), DOWN, buff=MED_SMALL_BUFF)

# Mini visualization inside
icon = Dot().get_grid(8, 8)
icon.set_height(box.get_height() * 0.6)
for dot in icon:
    dot.set_fill(opacity=random.random() ** 5)
icon.move_to(box).shift(DOWN * 0.3)

block = VGroup(box, title, icon)
```
