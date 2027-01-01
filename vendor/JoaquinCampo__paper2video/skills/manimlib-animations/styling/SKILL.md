# Styling

## Colors

### Color Palette

ManimGL uses hex color strings. The full palette follows the pattern `COLOR_SHADE` where shade goes from E (darkest) to A (lightest). The "C" variant is the default (e.g., `BLUE = BLUE_C`).

```python
# Blues
BLUE_E = "#1C758A"    # Darkest
BLUE_D = "#29ABCA"
BLUE_C = "#58C4DD"    # BLUE = BLUE_C
BLUE_B = "#9CDCEB"
BLUE_A = "#C7E9F1"    # Lightest

# Same pattern for:
# TEAL_E through TEAL_A    (TEAL = TEAL_C = "#5CD0B3")
# GREEN_E through GREEN_A  (GREEN = GREEN_C = "#83C167")
# YELLOW_E through YELLOW_A (YELLOW = YELLOW_C = "#FFFF00")
# GOLD_E through GOLD_A    (GOLD = GOLD_C = "#F0AC5F")
# RED_E through RED_A      (RED = RED_C = "#FC6255")
# MAROON_E through MAROON_A (MAROON = MAROON_C = "#C55F73")
# PURPLE_E through PURPLE_A (PURPLE = PURPLE_C = "#9A72AC")

# Greys
GREY_E = "#222222"    # Near black
GREY_D = "#444444"
GREY_C = "#888888"    # GREY = GREY_C
GREY_B = "#BBBBBB"
GREY_A = "#DDDDDD"    # Near white

# Black and White
WHITE = "#FFFFFF"
BLACK = "#000000"

# Special
PINK = "#D147BD"
LIGHT_PINK = "#DC75CD"
ORANGE = "#FF862F"
GREY_BROWN = "#736357"
DARK_BROWN = "#8B4513"
LIGHT_BROWN = "#CD853F"
GREEN_SCREEN = "#00FF00"

# Pure colors
PURE_RED = "#FF0000"
PURE_GREEN = "#00FF00"
PURE_BLUE = "#0000FF"

# Convenience aliases
BLUE = BLUE_C
TEAL = TEAL_C
GREEN = GREEN_C
YELLOW = YELLOW_C
GOLD = GOLD_C
RED = RED_C
MAROON = MAROON_C
PURPLE = PURPLE_C
GREY = GREY_C

# 3b1b gradient palette
COLORMAP_3B1B = [BLUE_E, GREEN, YELLOW, RED]
```

### Default colors

- `DEFAULT_MOBJECT_COLOR = WHITE` -- default for Text, Tex, Line, etc.
- `DEFAULT_LIGHT_COLOR = GREY_B` -- default for Axes, Arrow, Annulus
- `DEFAULT_VMOBJECT_STROKE_COLOR = GREY_A`
- `DEFAULT_VMOBJECT_FILL_COLOR = GREY_C`
- Circle default stroke color = `RED`

## Setting Colors

### set_color

Sets the overall color of a mobject (both stroke and fill if they have opacity).

```python
mob.set_color(RED)
mob.set_color(BLUE)
mob.set_color("#FF6600")          # Hex color strings work
```

### set_color_by_gradient

```python
mob.set_color_by_gradient(RED, YELLOW, GREEN)
group.set_submobject_colors_by_gradient(BLUE, RED)
```

## Stroke

Stroke is the outline/border of a VMobject.

```python
mob.set_stroke(color=BLUE, width=4, opacity=1)
mob.set_stroke(width=0)                   # Remove stroke

# Get stroke properties
mob.get_stroke_color()
mob.get_stroke_width()
mob.get_stroke_opacity()

# Stroke behind fill (useful for filled shapes with visible borders)
mob.set_stroke(color=BLACK, width=2, behind=True)
```

### Default stroke width

The default `DEFAULT_STROKE_WIDTH = 4.0` (configurable in config).

## Fill

Fill is the interior color of a VMobject.

```python
mob.set_fill(color=BLUE, opacity=0.5)
mob.set_fill(opacity=0)                   # Remove fill (transparent)
mob.set_fill(RED, 1)                      # Fully opaque red fill

# Get fill properties
mob.get_fill_color()
mob.get_fill_opacity()
```

### Common pattern: shape with fill and stroke

```python
circle = Circle(
    stroke_color=WHITE,
    stroke_width=2,
    fill_color=BLUE,
    fill_opacity=0.3,
)
```

## Opacity

```python
mob.set_opacity(0.5)              # Set overall opacity (both stroke and fill)
mob.set_fill(opacity=0.5)        # Fill opacity only
mob.set_stroke(opacity=0.5)      # Stroke opacity only
```

## set_style

Set multiple style properties at once.

```python
mob.set_style(
    stroke_color=BLUE,
    stroke_width=3,
    stroke_opacity=1.0,
    fill_color=GREEN,
    fill_opacity=0.5,
)
```

## VMobject-Specific Styling

### Backstroke

Adds a stroke behind the fill (common for text over backgrounds).

```python
mob.set_backstroke(color=BLACK, width=5)
# Equivalent to: mob.set_stroke(color, width, behind=True)
```

### Shading (for 3D)

```python
mob.set_shading(ambient=0.2, diffuse=0.5, specular=0.3)
# ambient: base brightness
# diffuse: directional light response
# specular: shininess highlights
```

### Depth test (3D)

```python
mob.apply_depth_test()            # Enable depth testing (objects behind others hidden)
mob.deactivate_depth_test()       # Disable depth testing
```

### Joint type

Controls how line joints are rendered.

```python
mob.set_joint_type("auto")        # Default
mob.set_joint_type("round")
mob.set_joint_type("bevel")
mob.set_joint_type("miter")
mob.set_joint_type("no_joint")    # Common for 3D wireframes
```

### Flat stroke (3D)

```python
mob.set_flat_stroke(True)         # Stroke width stays constant regardless of camera angle
mob.set_flat_stroke(False)        # Stroke width varies with perspective (3D default)
```

### Fix in frame

Pins a mobject to the camera frame (doesn't move with 3D camera rotations).

```python
title.fix_in_frame()              # Title stays on screen even in 3D
mob.unfix_from_frame()            # Release from frame
mob.is_fixed_in_frame()           # Check
```

## Text Styling

### Tex and Text color maps

```python
# t2c -- text-to-color map
text = Text("Hello World", t2c={"Hello": RED, "World": BLUE})
tex = Tex(R"x^2 + y^2 = r^2", t2c={"x": RED, "y": GREEN, "r": YELLOW})

# Select and color parts after creation
tex.set_color_by_tex("x", RED)
tex.set_color_by_tex_to_color_map({
    "x": RED,
    "y": GREEN,
    "r": YELLOW,
})

text.set_color_by_text("Hello", RED)
text.set_color_by_text_to_color_map({
    "Hello": RED,
    "World": BLUE,
})
```

### Text font and style maps (Text/MarkupText only)

```python
text = Text(
    "Hello World",
    font="Arial",                          # Global font
    t2f={"Hello": "Courier New"},          # Per-substring font
    t2s={"World": "ITALIC"},              # Per-substring slant
    t2w={"Hello": "BOLD"},                # Per-substring weight
    t2c={"Hello": RED},                   # Per-substring color
)
```

### Font size

```python
text = Text("Hello", font_size=72)
tex = Tex(R"x^2", font_size=60)

# Change after creation
text.scale(1.5)   # Scale changes font_size proportionally
```

### Line spacing (Text/MarkupText)

```python
text = Text("Line 1\nLine 2\nLine 3", lsh=1.2)
# lsh = line_spacing_height
```

## Matching Style

```python
mob2.match_style(mob1)            # Copy stroke/fill/opacity from mob1
mob2.match_color(mob1)            # Copy color from mob1
```

## Constructing with Style

Most mobjects accept style kwargs in their constructor:

```python
Circle(
    radius=2,
    stroke_color=BLUE,
    stroke_width=4,
    fill_color=BLUE,
    fill_opacity=0.3,
)

Rectangle(
    width=4, height=2,
    color=YELLOW,                  # Sets stroke_color
    fill_opacity=0.5,
)

Line(LEFT, RIGHT, stroke_color=RED, stroke_width=6)

Arrow(LEFT, RIGHT, fill_color=GREEN, fill_opacity=1)

Text("Hi", color=RED)              # Sets base_color -> fill_color

Tex(R"x^2", color=BLUE)           # Sets base_color -> fill_color
```

## z_index

Controls rendering order (higher z_index renders on top).

```python
mob.set_z_index(1)                 # Render on top of z_index=0
background.set_z_index(-1)         # Render behind everything

# The Scene's add() method sorts by z_index
```
