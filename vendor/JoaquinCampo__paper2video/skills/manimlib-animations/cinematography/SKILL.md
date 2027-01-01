# Cinematography: Making Animations Feel Like 3Blue1Brown

This skill covers the **craft** of manimlib animation — not what API exists, but how to use it to create the polished, fluid, intuitive animations that define 3b1b's style. These are the principles that separate "a manim scene" from "a 3b1b animation."

## Core Philosophy

3b1b animations succeed because they feel like a **continuous visual thought process**, not a slide deck. Every frame should either be showing something or transitioning to the next thing. The viewer should never feel a "cut."

---

## Principle 1: Visual Continuity — Transform, Don't Cut

**The #1 mistake:** Ending a scene with `FadeOut(everything)` and starting the next with `FadeIn(new_everything)`. This is a slide deck, not an animation.

**The 3b1b way:** Objects from one scene *become* objects in the next. The transition itself carries meaning.

### Bad: Slide-deck cut

```python
# Act 1
self.play(FadeOut(matrix), FadeOut(labels), FadeOut(header))

# Act 2
new_header = Text("Next topic")
self.play(FadeIn(new_header), FadeIn(new_diagram))
```

### Good: Morphing transition

```python
# The matrix rows BECOME the serving lanes
for i, row_group in enumerate(matrix_rows):
    row_group.generate_target()
    row_group.target.move_to(lane_positions[i])

self.play(
    *(MoveToTarget(row) for row in matrix_rows),
    FadeTransform(header, new_header),
    run_time=2,
)
```

### Techniques for visual continuity

| Technique | When to use | Example |
|-----------|-------------|---------|
| `ReplacementTransform(a, b)` | Object a becomes object b | Matrix cell → chip in a lane |
| `TransformFromCopy(a, b)` | a spawns b (a stays) | Source token → attention arrow |
| `FadeTransform(a, b)` | Cross-fade between unrelated objects | Header text changing |
| `generate_target()` + `MoveToTarget()` | Reposition existing objects | Grid rows sliding into lanes |
| `Transform` on a group | Reshape a composite object | Attention matrix reshaping |

### The "peel-off" pattern

When a composite visual should split into independent pieces:

```python
# A matrix visualization breaks into individual candidate lanes
matrix = VGroup(*all_cells)

# Group cells by candidate row
candidate_rows = [VGroup(*cells_in_row) for cells_in_row in row_groups]

# Animate each row sliding to its lane position
self.play(
    # Context rows compress into a "shared context" box
    ReplacementTransform(context_rows, cache_box),
    # Each candidate row slides to its own lane
    *(
        candidate_rows[i].animate.move_to(lane_targets[i])
        for i in range(num_candidates)
    ),
    run_time=2.5,
    rate_func=smooth,
)
```

---

## Principle 2: Liveness — Keep the Scene Breathing

A static frame feels dead. 3b1b scenes always have subtle motion — pulsing, tracking, rotating. This is achieved through **updaters**.

### The three levels of liveness

**Level 1: Position tracking** — Objects follow other objects.

```python
# Label always stays above the dot
label.add_updater(lambda m: m.next_to(dot, UP, buff=0.1))

# Score always matches the tracker
score.add_updater(lambda m: m.set_value(tracker.get_value()))
```

**Level 2: Reconstruction** — Objects are rebuilt every frame based on changing state.

```python
# Brace always wraps current width of the box
brace = always_redraw(Brace, box, DOWN)

# Attention arrow whose thickness reflects current weight
arrow = always_redraw(lambda: Arrow(
    source.get_center(), target.get_center(),
    stroke_width=2 + 6 * weight_tracker.get_value(),
    color=interpolate_color(GREY, YELLOW, weight_tracker.get_value()),
))
```

**Level 3: Ambient motion** — Continuous subtle animation that makes the scene feel alive.

```python
# Gentle glow pulse on important elements
def pulse_updater(mob, dt):
    t = mob.time if hasattr(mob, 'time') else 0
    mob.time = t + dt
    mob.set_stroke(opacity=0.7 + 0.3 * np.sin(t * 2))

key_element.add_updater(pulse_updater)

# Slow camera drift in 3D scenes
self.frame.add_updater(lambda m, dt: m.increment_theta(0.02 * dt))
```

### When to use each

- **Position tracking**: Any label, brace, or indicator that relates to a moving object.
- **Reconstruction**: When the object's *shape* changes (not just position). Braces, dynamic lines, computed labels.
- **Ambient motion**: Sparingly. Only on the 1-2 most important objects in the frame. Overuse makes the scene distracting.

---

## Principle 3: Spatial Metaphor — Show Concepts as Motion

Don't describe a concept with static labeled boxes. **Show it as movement.**

### Bad: Static diagram

```python
# "Attention" shown as a labeled rectangle
attn_box = Rectangle()
attn_label = Text("Attention")
attn_label.move_to(attn_box)
self.play(FadeIn(VGroup(attn_box, attn_label)))
```

### Good: Attention as animated flow

```python
# Attention shown as actual information flow between tokens
for i, source_tok in enumerate(query_tokens):
    for j, target_tok in enumerate(key_tokens):
        weight = attention_weights[i][j]
        if weight > threshold:
            arrow = Arrow(
                source_tok.get_center(),
                target_tok.get_center(),
                stroke_width=1 + 5 * weight,
                color=interpolate_color(GREY_D, YELLOW, weight),
                buff=0.15,
            )
            arrows.add(arrow)

# Draw all arrows with stagger
self.play(
    LaggedStart(*(ShowCreation(a) for a in arrows), lag_ratio=0.03),
    run_time=2,
)
```

### Showing "blocking" or "masking"

```python
# Bad: text that says "masked"
label = Text("Masked", color=RED)

# Good: an arrow that tries to connect and fizzles out
attempted_arrow = Arrow(source, target, color=RED)
self.play(
    ShowCreation(attempted_arrow, rate_func=rush_into),
    run_time=0.4,
)
self.play(
    attempted_arrow.animate.set_stroke(opacity=0).scale(0.5),
    run_time=0.3,
)
self.remove(attempted_arrow)
```

### Showing "independence" or "isolation"

```python
# Candidate lanes physically separate with gap growing
self.play(
    lane_1.animate.shift(UP * 0.5),
    lane_3.animate.shift(DOWN * 0.5),
    run_time=1.5,
)

# Dashed dividers appear between lanes
dividers = VGroup(*(
    DashedLine(LEFT * 3, RIGHT * 3, color=GREY_D, stroke_width=1)
    .move_to(between_positions[i])
    for i in range(num_gaps)
))
self.play(ShowCreation(dividers, lag_ratio=0.2))
```

---

## Principle 4: Mathematical Notation — Let the Equations Speak

For technical audiences, equations are the lingua franca. 3b1b doesn't just *say* the formula — he writes it, highlights it, transforms it.

### Show the equation, then animate what it means

```python
# Write the attention formula
attn_eq = Tex(
    R"\text{Attn}(Q, K, V) = \text{softmax}\!\left(\frac{QK^T}{\sqrt{d_k}} + M\right) V",
    t2c={"M": RED, "Q": BLUE, "K": TEAL, "V": GREEN},
    font_size=42,
)
self.play(Write(attn_eq))
self.wait()

# Highlight the mask term
mask_part = attn_eq["M"]
self.play(
    FlashAround(mask_part, color=RED),
    Indicate(mask_part, scale_factor=1.3),
)

# Show what M does — morph the equation
attn_eq_expanded = Tex(
    R"\text{Attn}(Q, K, V) = \text{softmax}\!\left(\frac{QK^T}{\sqrt{d_k}} + \begin{bmatrix} 0 & -\infty \\ 0 & 0 \end{bmatrix}\right) V",
    t2c={R"-\infty": RED, "Q": BLUE, "K": TEAL, "V": GREEN},
    font_size=42,
)
self.play(TransformMatchingStrings(attn_eq, attn_eq_expanded))
```

### Equation-to-visual correspondence

```python
# After showing the formula, highlight terms and point to their visual counterparts
arrow_to_matrix = Arrow(attn_eq["M"].get_bottom(), matrix_visual.get_top(), color=RED)
self.play(GrowArrow(arrow_to_matrix))
```

---

## Principle 5: Fill the Frame, Move the Camera

3b1b animations use the full `FRAME_WIDTH x FRAME_HEIGHT`. Objects are generous in size. The camera zooms, pans, and follows the action.

### Frame-filling objects

```python
# Bad: small matrix in the corner
matrix.scale(0.5).to_corner(UL)

# Good: matrix takes center stage
matrix.set_height(FRAME_HEIGHT * 0.6)
matrix.center()
```

### Camera as storytelling

```python
# Start wide (overview)
self.play(self.frame.animate.set_height(FRAME_HEIGHT * 1.3), run_time=0.5)

# Zoom into the critical detail
target_cell = cells[(3, 3)]
self.play(
    self.frame.animate.set_height(3).move_to(target_cell),
    run_time=1.5,
)
self.wait()  # Let them study the detail

# Pull back to reveal the consequence
self.play(
    self.frame.animate.set_height(FRAME_HEIGHT).move_to(ORIGIN),
    run_time=1.5,
)
```

### Backstroke for readability

When text overlaps busy backgrounds:

```python
label.set_backstroke(width=5)  # Adds outline behind text for contrast
```

---

## Principle 6: Draw, Don't Pop

`ShowCreation` draws a path; the viewer's eye follows it. `FadeIn` just pops an object into existence. Drawing is almost always more engaging.

### When to draw vs fade

| Object type | Animation | Why |
|-------------|-----------|-----|
| Lines, arrows, paths | `ShowCreation` | Eye follows the drawing direction |
| Geometric shapes | `ShowCreation` or `DrawBorderThenFill` | Shows the shape being constructed |
| Text, equations | `Write` | Mimics handwriting, feels natural |
| Labels, annotations | `FadeIn(shift=direction)` | Quick, non-distracting entrance |
| Groups appearing together | `LaggedStart(FadeIn, ..., lag_ratio=0.05)` | Cascade, not simultaneous pop |
| Objects leaving | `FadeOut(shift=direction)` or `Uncreate` | Direction hints where attention goes next |

### Directional FadeIn/FadeOut conveys meaning

```python
# Slide in from the direction of the data source
self.play(FadeIn(result, shift=LEFT * 0.5))  # "came from the left pipeline"

# Slide out toward the next stage
self.play(FadeOut(old_data, shift=RIGHT * 0.5))  # "going to the right pipeline"
```

---

## Principle 7: Layered Timing — Choreography

Sequential animations feel robotic. Overlapping animations feel choreographed.

### time_span for overlap

```python
self.play(
    # Title moves up while new content fades in
    title.animate.to_edge(UP, time_span=(0, 1.5)),
    FadeIn(diagram, shift=UP * 0.3, time_span=(0.5, 2)),
    ShowCreation(arrow, time_span=(1.2, 2.5)),
    Write(label, time_span=(1.8, 3)),
    run_time=3,
)
```

### Camera moves during transforms

```python
# Don't do this:
self.play(Transform(grid, new_grid))
self.play(self.frame.animate.shift(RIGHT))

# Do this:
self.play(
    Transform(grid, new_grid),
    self.frame.animate.shift(RIGHT * 2),
    run_time=3,
)
```

### Stagger rule of thumb

- **Related objects**: `lag_ratio=0.05-0.15` (fast cascade)
- **Independent objects**: `lag_ratio=0.2-0.4` (noticeable sequence)
- **Storytelling sequence**: Use `Succession` or separate `self.play()` calls

---

## Principle 8: Pacing — Let Key Moments Breathe

3b1b holds on important reveals. He doesn't rush past the payoff.

### Timing guidelines

| Moment | Pause duration |
|--------|---------------|
| After writing a key equation | `self.wait(1.5-2.0)` |
| After a dramatic reveal | `self.wait(2.0-3.0)` |
| Between steps in a derivation | `self.wait(0.5-1.0)` |
| After a transformation | `self.wait(1.0)` |
| Title card | `self.wait(1.5)` then transition |
| End of scene | `self.wait(2.0-3.0)` |

### Slower run_time for important animations

```python
# Routine setup — fast
self.play(FadeIn(axes), run_time=0.5)

# The key transformation — slow and deliberate
self.play(
    Transform(standard_mask, isolated_mask),
    run_time=3,
    rate_func=smooth,
)

# Quick cleanup
self.play(FadeOut(helper_lines), run_time=0.3)
```

---

## Principle 9: Color as Information, Not Decoration

3b1b uses color consistently to encode meaning, not for aesthetics.

### Establish a color language early and reuse it

```python
# Define once, use everywhere
USER_COLOR = BLUE_C     # Everything related to user context
CAND_COLOR = YELLOW     # Everything related to candidates
GOOD_COLOR = GREEN      # Positive outcomes, enabled features
BAD_COLOR = RED_C       # Problems, blocked paths, errors
MUTED_COLOR = GREY_B    # Secondary information, annotations
```

### Color reveals meaning

```python
# Before explanation: everything is white/grey
cells = VGroup(*(Square() for _ in range(36)))
cells.set_fill(GREY_D, 0.5)

# After explanation: color encodes regions
for cell in context_cells:
    cell.animate.set_fill(BLUE_D, 0.85)
for cell in candidate_cells:
    cell.animate.set_fill(YELLOW_D, 0.85)
```

### Gradients for continuous values

```python
# Attention weight shown as color intensity
color = interpolate_color(GREY_E, YELLOW, weight)
opacity = 0.3 + 0.7 * weight
arrow.set_stroke(color=color, opacity=opacity, width=1 + 4 * weight)
```

---

## Principle 10: Scene Structure — The Three-Act Pattern

Most 3b1b videos follow: **Setup → Development → Payoff**. Each scene within should too.

### Scene-level structure

```python
def construct(self):
    # ACT 1: Setup — establish the problem/context
    #   Show the situation, introduce objects, name things
    #   Duration: ~20-30% of total

    # ACT 2: Development — build understanding step by step
    #   The meat. Transform, derive, reveal.
    #   This is where morphing transitions shine.
    #   Duration: ~50-60% of total

    # ACT 3: Payoff — show the consequence or insight
    #   The "aha" moment. Keep it clean, punchy.
    #   End with a lingering hold on the key result.
    #   Duration: ~15-25% of total
```

### Within each act: build, don't dump

```python
# Bad: show everything at once
self.play(FadeIn(entire_diagram))

# Good: build piece by piece
self.play(ShowCreation(axes))                    # Foundation
self.play(ShowCreation(graph))                   # First layer
self.play(FadeIn(dot), ShowCreation(tangent))    # Focus point
self.play(Write(label))                          # Annotation
```

---

## Principle 11: Information Density — Multiple Panels, One Frame

3b1b frequently shows multiple related visualizations simultaneously. A single frame might contain a network diagram on the left, a scatter plot grid in the center, and a training curve at the bottom. This is NOT clutter — it's context.

### Side-by-side composition

```python
# Left panel: the architecture
network = make_mlp_icon(height=3.0)
network.to_edge(LEFT, buff=0.8)

# Center: scatter plots showing what each neuron learned
scatter_grid = make_scatter_grid(7, 8, data_func, size=1.0)
scatter_grid.next_to(network, RIGHT, buff=0.8)

# Bottom: training curves
axes = Axes(x_range=[0, 5000], y_range=[0, 1], width=10, height=2)
axes.to_edge(DOWN, buff=0.5)

# Arrows connecting network outputs to scatter columns
for i, layer_dot in enumerate(network.layers[-1]):
    arrow = Arrow(layer_dot.get_right(), scatter_grid[i * 8].get_left(), buff=0.1)
    arrow.set_stroke(GREY_B, 1)
```

### Progressive reveal with spatial layout

Don't show all panels at once. Build left-to-right, top-to-bottom:

```python
# Phase 1: Show the network
self.play(FadeIn(network))

# Phase 2: Arrows extend to scatter region
self.play(*(GrowArrow(a) for a in arrows), run_time=1)

# Phase 3: Scatter plots appear column by column
for col_plots in scatter_columns:
    self.play(FadeIn(col_plots, shift=RIGHT * 0.2), run_time=0.3)

# Phase 4: Training curve draws below
self.play(ShowCreation(train_graph), run_time=2)
```

---

## Principle 12: Progressive Opacity for Focus Management

3b1b uses opacity to create a visual hierarchy. The active element is full opacity; everything else fades. This guides the viewer's eye without removing context.

```python
# Fade everything except the current focus
self.play(
    current_block.animate.set_opacity(1.0),
    *(other.animate.set_opacity(0.25) for other in other_blocks),
    run_time=0.5,
)

# Do the detailed work on the focused block
self.play(detailed_animation)

# Restore everything
self.play(
    *(block.animate.set_opacity(1.0) for block in all_blocks),
    run_time=0.5,
)
```

This is especially important in pipeline/architecture diagrams where you zoom into one component at a time.

---

## Principle 13: Data-Driven Visuals

Don't show abstract placeholders — show actual values. 3b1b's matrices contain real numbers with colors encoding magnitude. His scatter plots show real distributions. His training curves use actual sigmoid shapes.

```python
# Bad: grey placeholder squares
grid = VGroup(*(Square().set_fill(GREY, 0.5) for _ in range(36)))

# Good: actual weight values with diverging color
import numpy as np
values = np.random.uniform(-5, 5, 36)
grid = VGroup()
for val in values:
    sq = Square(side_length=0.5)
    sq.set_fill(value_to_color(val), 0.9)
    grid.add(sq)
```

Even when the exact values don't matter, having realistic-looking data creates visual richness that abstract shapes cannot.

---

## Principle 14: Spatial Budget — Never Let Elements Overlap

**This is a top priority.** Text over graphs, labels over labels, annotations colliding — any overlap makes the animation unreadable. Plan the spatial layout of every frame like a budget.

### The Frame as a Budget

```python
# Frame dimensions to always keep in mind
FRAME_WIDTH = 14.22  # ~14.22 units wide
FRAME_HEIGHT = 8.0   # 8 units tall

# Safe content area (with edge buffers)
SAFE_WIDTH = FRAME_WIDTH - 2 * MED_LARGE_BUFF   # ~13.2
SAFE_HEIGHT = FRAME_HEIGHT - 2 * MED_LARGE_BUFF  # ~7.0
```

### Rule 1: Zone the Frame Before Coding

Before writing animation code, plan spatial zones. Common layouts:

```python
# Layout A: Header + Main + Annotations
# ┌─────────────────────────────────────┐
# │  HEADER (buff=0.35 from top)        │  ← UP, 0.5 units tall
# ├─────────────────────────────────────┤
# │                    │                │
# │   PRIMARY VISUAL   │  EQUATIONS/    │  ← CENTER, 5-6 units tall
# │   (matrix, graph)  │  ANNOTATIONS   │
# │                    │                │
# ├─────────────────────────────────────┤
# │  LEGEND / STEP LABELS              │  ← DOWN, 1-1.5 units tall
# └─────────────────────────────────────┘

# Layout B: Side by Side
# ┌──────────┬──────────────────────────┐
# │  HEADER  │                          │
# ├──────────┤                          │
# │  PANEL A │      PANEL B             │
# │          │                          │
# ├──────────┴──────────────────────────┤
# │  BOTTOM ANNOTATIONS                │
# └─────────────────────────────────────┘
```

### Rule 2: Check Bounds Before Placing

Always verify that a new element doesn't collide with existing ones:

```python
# BAD: absolute position that might collide
label.move_to(RIGHT * 3 + UP * 2)

# GOOD: position relative to existing elements, with buffer
label.next_to(existing_element, DOWN, buff=0.4)

# BETTER: check if it fits
if label.get_bottom()[1] < -FRAME_HEIGHT / 2 + MED_LARGE_BUFF:
    # Too close to bottom — use camera zoom or reposition
    label.next_to(existing_element, RIGHT, buff=0.3)
```

### Rule 3: Remove Before Replacing

When cycling through annotations (step labels, equations), **always FadeOut or FadeTransform the old one** before adding the new one. Never let old and new annotations coexist at the same position.

```python
# GOOD: FadeTransform replaces in-place
self.play(FadeTransform(step_label_1, step_label_2))

# BAD: adding step_label_2 without removing step_label_1
self.play(FadeIn(step_label_2))  # step_label_1 is still there!
```

### Rule 4: BackgroundRectangle for Text Over Busy Areas

When text must go over a grid, graph, or colored region:

```python
# Option A: BackgroundRectangle
bg = BackgroundRectangle(label, fill_opacity=0.85, buff=0.1)
bg.set_fill(BG_DEEP)  # or BLACK
self.add(bg, label)

# Option B: Backstroke (lighter touch)
label.set_backstroke(BG_DEEP, 5)

# Option C: set_z_index to ensure it renders on top
label.set_z_index(10)
label.set_backstroke(BG_DEEP, 5)
```

### Rule 5: Stacking Awareness for Annotations

When multiple annotations stack vertically (braces, labels, equations), calculate total height:

```python
# BAD: multiple annotations below the same element
brace.next_to(axes, DOWN, buff=0.05)
brace_label.next_to(brace, DOWN, buff=0.1)
headline.next_to(brace_label, DOWN, buff=0.2)
# Total height: brace + label + headline ≈ 1.5 units
# If axes.get_bottom() is at y=-2, annotations go to y=-3.5 (off screen!)

# GOOD: check total stack height before placing
stack = VGroup(brace, brace_label, headline)
if stack.get_height() + 0.3 > abs(axes.get_bottom()[1] - (-FRAME_HEIGHT / 2)):
    # Won't fit — shrink fonts or use side placement
    headline.scale(0.8)
```

### Rule 6: Use Camera Zoom Instead of Cramming

When too many elements need to be visible simultaneously, **zoom the camera** rather than shrinking everything to fit:

```python
# BAD: shrinking everything to fit
group.scale(0.5)  # Now nothing is readable

# GOOD: zoom in to the relevant area, context fades
self.play(
    self.frame.animate.set_height(5).move_to(focus_area),
    *(other.animate.set_opacity(0.2) for other in context_elements),
    run_time=1.5,
)
```

### Rule 7: Labels Near Converging Elements

When multiple labels could end up at similar positions (e.g., curve endpoints):

```python
# BAD: all labels at x=6.2, overlapping
for curve, label in zip(curves, labels):
    label.next_to(axes.c2p(6.2, curve_end_y), RIGHT, buff=0.1)

# GOOD: check for collisions and stagger
placed = []
for curve, label in zip(curves, labels):
    label.next_to(axes.c2p(6.2, curve_end_y), RIGHT, buff=0.1)
    for prev in placed:
        while abs(label.get_center()[1] - prev.get_center()[1]) < label.get_height() + 0.05:
            label.shift(DOWN * 0.15)
    placed.append(label)
```

### Rule 8: Phase Elements In and Out

Don't show all annotations simultaneously. Show them in phases, removing what's no longer needed:

```python
# BAD: everything on screen at once
self.add(diagram, labels, equations, braces, legend, annotations)

# GOOD: progressive reveal with cleanup
self.play(FadeIn(diagram))
self.play(Write(equation_1))
self.wait(1)
self.play(FadeOut(equation_1), Write(equation_2))  # Replace, don't accumulate
```

---

## Checklist: Before Committing an Animation

Before considering a scene "done," verify:

- [ ] **No overlapping elements** — every text/label/annotation has clear space around it, nothing is placed on top of another element
- [ ] **No FadeOut-everything → FadeIn-everything transitions** between acts
- [ ] **At least one updater** keeping something alive during waits
- [ ] **Objects are large enough** — use at least 50% of frame height for primary visuals
- [ ] **Key concepts have Tex equations**, not just Text descriptions
- [ ] **Arrows and paths use ShowCreation**, not FadeIn
- [ ] **Color is consistent** across all acts (same concept = same color)
- [ ] **Camera moves** at least once (zoom, pan, or reframe)
- [ ] **Pauses after reveals** — `self.wait()` after every important moment
- [ ] **Overlapping timing** in at least one multi-animation play() call
- [ ] **Transitions tell a story** — objects from one act morph into the next
- [ ] **Backstroke on all text** over busy backgrounds (`set_backstroke(BLACK, 3)`)
- [ ] **Background is pure black** (`#000000`), not the manimlib default grey
- [ ] **Data-driven visuals** — matrices/grids show real values with color encoding, not grey placeholders
- [ ] **Annotation cleanup** — old step labels / annotations are removed before new ones appear
- [ ] **Bottom-of-frame clearance** — stacked annotations don't extend below the visible frame
