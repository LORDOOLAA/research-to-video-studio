# Positioning

All positioning methods return `self`, so they can be chained.

## Absolute Positioning

### move_to

Move a mobject's center to a point.

```python
mob.move_to(ORIGIN)                # Center of screen
mob.move_to(RIGHT * 2 + UP)       # 2 right, 1 up from center
mob.move_to([1, 2, 0])            # Explicit coordinates
mob.move_to(other_mob)             # Move to another mob's center
mob.move_to(other_mob, aligned_edge=LEFT)  # Align left edges at other_mob's center
```

### shift

Translate by a vector (relative move).

```python
mob.shift(RIGHT)                   # Move 1 unit right
mob.shift(RIGHT * 2 + UP * 3)     # Move 2 right and 3 up
mob.shift(LEFT, DOWN)              # Multiple vectors are summed
```

### to_edge

Move to the edge of the frame.

```python
mob.to_edge(UP)                    # Top edge, centered horizontally
mob.to_edge(LEFT)                  # Left edge, centered vertically
mob.to_edge(DOWN, buff=0.5)       # Bottom edge with 0.5 buffer (default: MED_LARGE_BUFF=0.5)
mob.to_edge(RIGHT, buff=1.0)      # Right edge with 1.0 buffer
```

### to_corner

Move to a corner of the frame.

```python
mob.to_corner(UL)                  # Upper-left corner
mob.to_corner(DR)                  # Down-right corner
mob.to_corner(UR, buff=0.5)       # Upper-right with buffer
```

### center

Move center to ORIGIN.

```python
mob.center()                       # Same as mob.move_to(ORIGIN)
```

### shift_onto_screen

Shift minimally to ensure the mobject is within the frame bounds.

```python
mob.shift_onto_screen(buff=MED_SMALL_BUFF)
```

## Relative Positioning

### next_to

Position relative to another mobject or point.

```python
# Basic usage
label.next_to(circle, UP)                    # Above circle
label.next_to(circle, RIGHT)                 # Right of circle
label.next_to(circle, DOWN, buff=0.5)        # Below with 0.5 buffer
label.next_to(circle, LEFT, buff=0)          # Flush left

# Default buff is MED_SMALL_BUFF (0.25)

# Relative to a point
label.next_to(ORIGIN, UP)

# With alignment
label.next_to(circle, DOWN, aligned_edge=LEFT)  # Below, left-aligned

# Next to specific submobject part
label.next_to(circle, UR)                    # Upper-right of circle
```

### align_to

Align an edge with another mobject's edge.

```python
mob.align_to(other, UP)            # Align top edges
mob.align_to(other, LEFT)          # Align left edges
mob.align_to(other, RIGHT)         # Align right edges
mob.align_to(other, DOWN)          # Align bottom edges
```

### match_x / match_y / match_z

Match a single coordinate with another mobject.

```python
mob.match_x(other)                 # Same x-coordinate center
mob.match_y(other)                 # Same y-coordinate center
```

## Sizing

### scale

Scale uniformly about the center.

```python
mob.scale(2)                       # Double size
mob.scale(0.5)                     # Half size
mob.scale(2, about_point=ORIGIN)   # Scale about the origin
mob.scale(2, about_edge=DOWN)      # Scale keeping bottom edge fixed
```

### set_width / set_height / set_depth

Set to an absolute dimension.

```python
mob.set_width(4)                   # Set width to 4 units
mob.set_height(3)                  # Set height to 3 units
mob.set_width(4, stretch=True)     # Stretch (don't preserve aspect ratio)
mob.set_height(3, stretch=True)    # Stretch vertically only
```

### stretch

Stretch along a specific dimension.

```python
mob.stretch(2, dim=0)              # Stretch to 2x width
mob.stretch(0.5, dim=1)           # Compress to 0.5x height
mob.stretch(3, dim=0, about_point=LEFT * 2)  # Stretch about a point
mob.stretch(2, dim=0, about_edge=LEFT)       # Stretch keeping left edge fixed
```

### rescale_to_fit

```python
mob.rescale_to_fit(4, dim=0)       # Set width to 4
mob.rescale_to_fit(3, dim=1)       # Set height to 3
mob.rescale_to_fit(4, dim=0, stretch=True)  # Stretch width
```

### replace

Make one mobject match the size and position of another.

```python
mob.replace(target)                # Match bounding box
mob.replace(target, stretch=True)  # Match exactly, stretching if needed
mob.replace(target, dim_to_match=0)  # Match only width
```

### match_width / match_height

```python
mob.match_width(other)
mob.match_height(other)
```

## Arrangement

### VGroup.arrange

```python
group = VGroup(a, b, c)

# Horizontal layout
group.arrange(RIGHT)                       # Left to right
group.arrange(RIGHT, buff=0.5)             # With spacing
group.arrange(RIGHT, aligned_edge=UP)      # Top-aligned row
group.arrange(RIGHT, aligned_edge=DOWN)    # Bottom-aligned row

# Vertical layout
group.arrange(DOWN)                        # Top to bottom
group.arrange(DOWN, buff=0.3)              # With spacing
group.arrange(DOWN, aligned_edge=LEFT)     # Left-aligned column

# Center alignment (default)
group.arrange(RIGHT, center=True)          # Center the group
```

### VGroup.arrange_in_grid

```python
group.arrange_in_grid(rows=3, cols=4, buff=0.5)
group.arrange_in_grid(rows=2, buff=MED_SMALL_BUFF, aligned_edge=LEFT)
```

## Coordinate Conversion

### Axes coordinate conversion

```python
axes = Axes(x_range=[-5, 5], y_range=[-3, 3])

# Coords to point (scene coordinates)
point = axes.c2p(2, 3)            # Where (2, 3) appears in the scene
point = axes.coords_to_point(2, 3)  # Full name

# Point to coords
x, y = axes.p2c(point)            # Scene point back to axis coordinates
x, y = axes.point_to_coords(point)  # Full name

# Input to graph point
graph = axes.get_graph(lambda x: x**2)
point = axes.i2gp(2, graph)       # Point on graph where x=2
point = axes.input_to_graph_point(2, graph)  # Full name
```

### NumberPlane

```python
plane = NumberPlane()
point = plane.c2p(1, 2)
x, y = plane.p2c(point)
```

### ComplexPlane

```python
cplane = ComplexPlane()
point = cplane.n2p(1 + 2j)        # Complex number to point
z = cplane.p2n(point)              # Point to complex number
```

### NumberLine

```python
line = NumberLine(x_range=[-5, 5])
point = line.n2p(3)                # Number to point
num = line.p2n(point)              # Point to number
```

## Getting Positions

```python
mob.get_center()                   # Center point [x, y, z]
mob.get_top()                      # Top edge center
mob.get_bottom()                   # Bottom edge center
mob.get_left()                     # Left edge center
mob.get_right()                    # Right edge center
mob.get_corner(UL)                 # Upper-left corner
mob.get_corner(DR)                 # Down-right corner
mob.get_edge_center(UP)            # Same as get_top()

mob.get_width()                    # Width
mob.get_height()                   # Height

mob.get_x()                        # x-coordinate of center
mob.get_y()                        # y-coordinate of center
mob.get_z()                        # z-coordinate of center

# For Lines/Arrows
line.get_start()                   # Start point
line.get_end()                     # End point
line.get_vector()                  # end - start
line.get_length()
line.get_angle()
line.get_unit_vector()
```

## Rotation

```python
mob.rotate(45 * DEG)                           # Rotate 45 degrees (about center)
mob.rotate(PI / 4, about_point=ORIGIN)         # Rotate about the origin
mob.rotate(90 * DEG, axis=RIGHT)               # Rotate about the x-axis (3D)
mob.rotate(PI, axis=UP, about_point=ORIGIN)    # Rotate about y-axis at origin
```

## Flipping

```python
mob.flip()                         # Flip horizontally (about vertical axis)
mob.flip(UP)                       # Flip about horizontal axis
mob.flip(axis=RIGHT)               # Flip about the x-axis
```

## apply_function

Apply an arbitrary function to every point of the mobject.

```python
mob.apply_function(lambda p: p + np.array([p[1], 0, 0]))  # Shear
mob.apply_complex_function(lambda z: z**2)                  # Complex transform
mob.apply_matrix([[2, 1], [0, 1]])                          # Matrix transform
```
