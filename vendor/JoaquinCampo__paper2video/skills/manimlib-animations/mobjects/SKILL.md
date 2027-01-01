# Mobjects (Mathematical Objects)

All visible elements in manimlib are Mobjects. The most common base class is `VMobject` (vectorized mobject, using bezier curves).

## Text and Math

### Text

Plain text rendering via Pango/manimpango.

```python
# Basic text
text = Text("Hello World")
text = Text("Hello", font_size=72)
text = Text("Hello", font="Arial")

# Text styling maps
text = Text(
    "Hello World",
    t2c={"Hello": RED, "World": BLUE},    # text-to-color
    t2f={"Hello": "Arial"},                # text-to-font
    t2s={"World": "ITALIC"},               # text-to-slant (NORMAL, ITALIC, OBLIQUE)
    t2w={"Hello": "BOLD"},                 # text-to-weight (NORMAL, BOLD)
)

# Text is a StringMobject -- you can select parts
text = Text("Hello World")
hello_part = text.select_part("Hello")     # Returns VGroup of matching glyphs
text.set_parts_color("World", BLUE)        # Color specific parts

# Selecting by index
text[0]   # First glyph
text[0:5] # First 5 glyphs
```

### Tex (LaTeX math)

```python
# Math expression
eq = Tex(R"e^{i\pi} + 1 = 0")
eq = Tex(R"\int_0^1 x^2 \, dx = \frac{1}{3}")

# Multiple string args are auto-isolated (useful for selecting parts)
eq = Tex("x^2", "+", "y^2", "=", "1")
eq[0]    # The "x^2" part
eq[2]    # The "y^2" part

# Color specific tex substrings
eq = Tex(
    R"e^{i\pi} + 1 = 0",
    t2c={R"\pi": RED, "e": BLUE},
)

# Font size
eq = Tex(R"x^2 + y^2 = r^2", font_size=60)

# Selecting parts
eq.select_part("x")           # VGroup of all "x" glyphs
eq.select_parts("x")          # Same as select_part, returns VGroup
eq.set_parts_color("x", RED)  # Color all x's red

# Make a number changeable (returns a DecimalNumber inside the Tex)
eq = Tex("f(2) = 4")
num = eq.make_number_changeable("2")
num.set_value(3)  # Changes the displayed number
```

### TexText (LaTeX text mode)

Like `Tex` but without the `align*` math environment. For regular LaTeX text.

```python
title = TexText("This is a \\textbf{title}")
title = TexText(R"Section \ref{intro}")
```

### Code

Syntax-highlighted code blocks via Pygments.

```python
code = Code(
    "def hello():\n    print('hi')",
    language="python",
    font="Consolas",
    font_size=24,
    code_style="monokai",
)
```

## Geometry

### Basic shapes

```python
# Circle
circle = Circle()                              # Default: radius=1, stroke RED
circle = Circle(radius=2, color=BLUE)
circle = Circle(fill_color=GREEN, fill_opacity=0.5)
circle.point_at_angle(45 * DEG)                # Point on circumference

# Dot
dot = Dot()                                    # Default at ORIGIN, radius=0.08
dot = Dot(point=RIGHT * 2, color=YELLOW)
dot = SmallDot(point=UP)                       # radius=0.04

# Square
square = Square(side_length=2)
square = Square(side_length=3, color=GREEN, fill_opacity=0.3)

# Rectangle
rect = Rectangle(width=4, height=2)
rect = Rectangle(width=3, height=1, color=YELLOW, fill_opacity=0.5)

# RoundedRectangle
rrect = RoundedRectangle(width=4, height=2, corner_radius=0.5)

# Polygon
triangle = Polygon([-1, 0, 0], [1, 0, 0], [0, 2, 0])
pentagon = RegularPolygon(n=5)
tri = Triangle()                               # Equilateral triangle

# Ellipse
ellipse = Ellipse(width=4, height=2)
```

### Lines and Arrows

```python
# Line
line = Line(LEFT, RIGHT)
line = Line(start=[-2, 0, 0], end=[2, 1, 0])
line = Line(dot1, dot2)                        # Between mobject centers
line.get_length()
line.get_angle()
line.get_unit_vector()

# DashedLine
dashed = DashedLine(LEFT * 3, RIGHT * 3)
dashed = DashedLine(UP, DOWN, dash_length=0.1)

# Arrow (filled, triangular tip)
arrow = Arrow(LEFT, RIGHT)
arrow = Arrow(LEFT, RIGHT, buff=0.5)           # Buffer from start/end
arrow = Arrow(LEFT, RIGHT, thickness=5)        # Thicker shaft
arrow = Arrow(LEFT, RIGHT, color=RED)

# StrokeArrow (stroke-based, simpler)
sarrow = StrokeArrow(LEFT, RIGHT, stroke_width=5)

# Vector (Arrow from ORIGIN)
vec = Vector(RIGHT * 2)
vec = Vector([1, 2, 0], color=YELLOW)

# CurvedArrow
carrow = CurvedArrow(LEFT, RIGHT)  # Default arc angle

# Arc
arc = Arc(start_angle=0, angle=PI/2, radius=2)
arc = ArcBetweenPoints(LEFT, RIGHT, angle=TAU/4)
```

### Elbow (right angle marker)

```python
elbow = Elbow(width=0.2, angle=0)
```

## Coordinate Systems

### Axes

```python
# Basic 2D axes
axes = Axes(
    x_range=[-5, 5, 1],     # [min, max, step]
    y_range=[-3, 3, 1],
)

# Customized axes
axes = Axes(
    x_range=[-5, 5, 1],
    y_range=[-3, 3, 1],
    width=10,                 # Total pixel width
    height=6,                 # Total pixel height
    axis_config=dict(
        include_tip=True,
        include_ticks=True,
    ),
)

# Add coordinate labels
axes.add_coordinate_labels()

# Graph a function
graph = axes.get_graph(lambda x: x**2, color=BLUE)
graph = axes.get_graph(lambda x: np.sin(x), x_range=[-PI, PI])

# Key methods
axes.c2p(x, y)              # Coords to point (scene coordinates)
axes.p2c(point)              # Point to coords
axes.i2gp(x, graph)         # Input to graph point (point ON the graph at x)
axes.get_graph_label(graph, "f(x)")
axes.get_v_line_to_graph(x, graph)
axes.get_h_line_to_graph(x, graph)
axes.get_tangent_line(x, graph, length=4)
axes.get_riemann_rectangles(graph, x_range=[0, 4], dx=0.25)
axes.get_area_under_graph(graph, x_range=[0, 2])
axes.get_axis_labels("x", "y")
```

### NumberPlane

A grid-based coordinate system.

```python
plane = NumberPlane()
plane = NumberPlane(
    x_range=[-8, 8, 1],
    y_range=[-4, 4, 1],
    background_line_style=dict(stroke_color=BLUE_D, stroke_width=2),
)

# For nonlinear transforms, add more sample points first
plane.prepare_for_nonlinear_transform(num_inserted_curves=50)
plane.apply_complex_function(lambda z: z**2)
```

### ComplexPlane

Extends NumberPlane for complex numbers.

```python
plane = ComplexPlane()
plane.n2p(1 + 2j)          # Complex number to point
plane.p2n(point)            # Point to complex number
plane.add_coordinate_labels()
```

### ThreeDAxes

```python
axes = ThreeDAxes(
    x_range=[-6, 6, 1],
    y_range=[-5, 5, 1],
    z_range=[-4, 4, 1],
)
axes.add_axis_labels()

# Graph a 3D surface on the axes
surface = axes.get_graph(lambda x, y: np.sin(x) * np.cos(y))
```

## Numbers

### DecimalNumber

```python
num = DecimalNumber(3.14)
num = DecimalNumber(0, num_decimal_places=0)    # Integer display
num = DecimalNumber(0, num_decimal_places=4)    # 4 decimal places
num = DecimalNumber(100, include_sign=True)     # Shows +100
num = DecimalNumber(42, font_size=72)
num = DecimalNumber(0, unit=R"^\circ")          # Adds degree symbol

num.set_value(2.718)         # Update displayed value
num.get_value()              # Get current value
num.increment_value(1)       # Add 1 to current value
```

### Integer

```python
n = Integer(5)
n.set_value(10)
n.get_value()  # Returns int
```

### ValueTracker

See core-concepts for full details. Not displayed -- purely stores a value for updaters.

```python
t = ValueTracker(0)
t.get_value()
t.set_value(5)
t.increment_value(0.1)
```

## Layout and Grouping

### VGroup

Groups VMobjects together so they can be manipulated as one unit.

```python
group = VGroup(circle, square, triangle)
group = VGroup(*[Dot() for _ in range(10)])

# Arrangement
group.arrange(RIGHT, buff=0.5)                # Horizontal line
group.arrange(DOWN, buff=0.3)                 # Vertical stack
group.arrange(RIGHT, aligned_edge=UP)         # Align tops
group.arrange_in_grid(rows=3, cols=4, buff=0.5)

# Access submobjects
group[0]                      # First element
group[-1]                     # Last element
group[1:4]                    # Slice (returns new VGroup)

# All Mobject methods work on the group
group.shift(RIGHT)
group.scale(0.5)
group.set_color(RED)
```

### Group

For non-VMobject mobjects (surfaces, point clouds). Works the same as VGroup but doesn't require VMobject children.

```python
group = Group(surface1, surface2)
```

### Brace

```python
brace = Brace(mobject, direction=DOWN)
brace = Brace(mobject, direction=RIGHT, buff=0.2)

# Get label
brace_label = brace.get_tex("n")         # Tex label at brace tip
brace_label = brace.get_text("length")   # Text label at brace tip
brace.put_at_tip(some_mob)               # Position any mob at the tip
```

### BraceLabel / BraceText

```python
bl = BraceLabel(mob, "x^2", brace_direction=DOWN)
# bl.brace is the Brace, bl.label is the Tex
bt = BraceText(mob, "width", brace_direction=UP)
```

### SurroundingRectangle

```python
rect = SurroundingRectangle(mobject, buff=SMALL_BUFF, color=YELLOW)
```

### BackgroundRectangle

```python
bg = BackgroundRectangle(mobject, fill_opacity=0.75, buff=0.1)
```

## SVG and Images

### SVGMobject

```python
from manimlib.mobject.svg.svg_mobject import SVGMobject
svg = SVGMobject("path/to/file.svg")
svg.set_height(3)
```

### ImageMobject

```python
from manimlib.mobject.types.image_mobject import ImageMobject
img = ImageMobject("path/to/image.png")
img.set_height(4)
```

## Point Clouds

### DotCloud

High-performance rendering of many dots.

```python
points = np.random.randn(1000, 3)
cloud = DotCloud(points, color=BLUE, radius=0.05)
cloud.set_glow_factor(0.5)
```

### GlowDot

A dot with a glow effect (used often for light sources).

```python
from manimlib.mobject.types.dot_cloud import GlowDot
glow = GlowDot(point=ORIGIN, color=YELLOW, radius=0.5)
```

## Vector Fields

```python
from manimlib.mobject.vector_field import VectorField, StreamLines

# Arrow-based vector field
vf = VectorField(
    lambda p: np.array([-p[1], p[0], 0]),
    coordinate_system=plane,
)

# Animated stream lines
stream = StreamLines(
    lambda p: np.array([-p[1], p[0], 0]),
    coordinate_system=plane,
)
```

## Other Mobjects

### Matrix

```python
from manimlib.mobject.matrix import Matrix, IntegerMatrix, DecimalMatrix
m = Matrix([[1, 2], [3, 4]])
m = IntegerMatrix([[1, 0], [0, 1]])
```

### ParametricCurve

```python
from manimlib.mobject.functions import ParametricCurve
curve = ParametricCurve(
    lambda t: np.array([np.cos(t), np.sin(t), 0]),
    t_range=[0, TAU],
)
```

### NumberLine

```python
from manimlib.mobject.number_line import NumberLine
line = NumberLine(x_range=[-5, 5, 1])
line.n2p(3)         # Number to point
line.p2n(point)     # Point to number
line.add_numbers()
```
