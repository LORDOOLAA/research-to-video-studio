# 3D Scenes

## ThreeDScene Setup

`ThreeDScene` extends `Scene` with 3D-specific defaults:

```python
class ThreeDScene(Scene):
    samples = 4                          # 4x multisampling (anti-aliasing)
    default_frame_orientation = (-30, 70)  # Default camera angles (theta, phi) in degrees
    always_depth_test = True             # Auto-enable depth testing on added mobjects
```

```python
class My3DScene(ThreeDScene):
    def construct(self):
        # Camera is already oriented at (-30, 70) degrees
        axes = ThreeDAxes()
        self.add(axes)

        # ThreeDScene.add() automatically:
        # 1. Calls apply_depth_test() on mobjects
        # 2. Sets flat_stroke to False for VMobjects with stroke
        self.wait()
```

### Important: ThreeDScene.add()

The `add()` method in `ThreeDScene` has extra behavior:

```python
def add(self, *mobjects, set_depth_test=True, perp_stroke=True):
    # For each mobject:
    # - If set_depth_test=True and not fixed_in_frame: applies depth testing
    # - If perp_stroke=True and has stroke: sets flat_stroke to False
```

To add a 2D HUD element that ignores the camera:

```python
title = Text("My Title")
title.fix_in_frame()           # Pin to camera frame
title.to_corner(UL)
self.add(title)
```

## Camera Control

The camera frame is accessible as `self.frame` (a `CameraFrame` mobject).

### Reorient (set absolute angles)

```python
# reorient(theta_degrees, phi_degrees, gamma_degrees, center, height)
# theta = rotation around vertical axis
# phi = tilt from top (0=looking down, 90=eye level, 180=looking up)
# gamma = roll

self.frame.reorient(-30, 70)                        # Default 3D view
self.frame.reorient(0, 90)                           # Eye-level, looking along z
self.frame.reorient(45, 60)                          # Rotated view
self.frame.reorient(0, 0)                            # Top-down (looking at xy-plane)
self.frame.reorient(-30, 70, center=[1, 0, 0])      # Set center too
self.frame.reorient(-30, 70, height=10)              # Set height (zoom)
```

### Animate camera movement

```python
# Smooth camera rotation
self.play(self.frame.animate.reorient(-60, 75), run_time=3)

# Move camera center
self.play(self.frame.animate.move_to([2, 0, 0]))

# Zoom in/out
self.play(self.frame.animate.set_height(6))          # Zoom in
self.play(self.frame.animate.scale(1.5))              # Zoom out

# Combine movements
self.play(
    self.frame.animate.reorient(30, 80).move_to(UP).set_height(5),
    run_time=3,
)
```

### Incremental rotation

```python
# Increment angles (by radians, by default)
self.frame.increment_theta(30 * DEG)
self.frame.increment_phi(10 * DEG)

# Set specific angles (in radians)
self.frame.set_euler_angles(theta=PI/4, phi=PI/3)
```

### Ambient rotation

Continuously rotate the camera.

```python
# Using the built-in method
self.frame.add_ambient_rotation(angular_speed=3 * DEG)  # 3 degrees/second

# Manual updater (more control)
self.frame.add_updater(lambda m, dt: m.increment_theta(2 * DEG * dt))

# To stop ambient rotation
self.frame.clear_updaters()
```

### Camera frame methods

```python
self.frame.get_center()
self.frame.get_width()
self.frame.get_height()
self.frame.get_theta()              # Current theta in radians
self.frame.get_phi()                # Current phi in radians
self.frame.get_gamma()              # Current gamma in radians
self.frame.get_euler_angles()       # [theta, phi, gamma]
self.frame.get_scale()              # Current zoom scale
self.frame.to_default_state()       # Reset to initial position/orientation
self.frame.get_implied_camera_location()  # 3D position of camera
```

### Euler axes

```python
# Default: "zxz" (for looking at the xy-plane)
# Use "zxy" for looking at the xz-plane (ground plane)
self.set_floor_plane("xz")          # Changes euler axes and convention
```

## Light Source

The camera has a light source (used for surface shading).

```python
# Access light source position
light_pos = self.camera.light_source.get_center()

# Move the light
self.camera.light_source.move_to([5, 5, 10])

# Use a GlowDot to visualize the light
from manimlib.mobject.types.dot_cloud import GlowDot
light = GlowDot(point=[5, 5, 10], color=YELLOW, radius=0.5)
self.add(light)
```

## Surfaces

### Surface (base class)

All surfaces are defined by a `uv_func(u, v)` that maps 2D parameters to 3D points.

```python
class CustomSurface(Surface):
    def uv_func(self, u, v):
        return np.array([u, v, np.sin(u) * np.cos(v)])

surface = CustomSurface(
    u_range=[-PI, PI],
    v_range=[-PI, PI],
    resolution=(101, 101),
    color=BLUE,
    opacity=0.8,
    shading=(0.3, 0.2, 0.4),  # (ambient, diffuse, specular)
)
```

### ParametricSurface

Inline surface definition:

```python
from manimlib.mobject.types.surface import ParametricSurface

surface = ParametricSurface(
    lambda u, v: np.array([u, v, np.sin(u) * np.cos(v)]),
    u_range=[-3, 3],
    v_range=[-3, 3],
    resolution=(50, 50),
    color=BLUE_E,
    opacity=0.9,
)
```

### SurfaceMesh

Overlays a wireframe mesh on a surface.

```python
surface = Sphere()
mesh = SurfaceMesh(
    surface,
    resolution=(21, 11),
    stroke_width=1,
    stroke_color=GREY_A,
)
self.add(surface, mesh)
```

### TexturedSurface

Apply an image texture to a surface.

```python
from manimlib.mobject.types.surface import TexturedSurface
textured = TexturedSurface(surface, "earth_texture.jpg")
```

## 3D Primitives

### Sphere

```python
sphere = Sphere(radius=1, color=BLUE)
sphere = Sphere(
    radius=2,
    u_range=(0, TAU),       # Longitude range
    v_range=(0, PI),         # Latitude range (0=north pole, PI=south pole)
    resolution=(101, 51),
    color=BLUE_D,
    opacity=0.8,
)
```

### Torus

```python
torus = Torus(r1=3, r2=1)   # r1=major radius, r2=minor radius
torus = Torus(r1=2, r2=0.5, color=TEAL)
```

### Cylinder

```python
cyl = Cylinder(height=2, radius=1, color=GREEN)
cyl = Cylinder(
    height=3,
    radius=0.5,
    axis=UP,                  # Direction of the cylinder axis (default: OUT)
    color=RED,
)
```

### Cone

```python
cone = Cone(height=2, radius=1)
```

### Line3D

A 3D cylinder connecting two points.

```python
line3d = Line3D(
    start=np.array([-2, 0, 0]),
    end=np.array([2, 1, 3]),
    width=0.05,
    color=YELLOW,
)
```

### Cube

```python
cube = Cube(side_length=2, color=BLUE, opacity=1)
cube = Cube(
    side_length=2,
    color=BLUE,
    opacity=0.8,
    shading=(0.1, 0.5, 0.1),
)
```

### VCube (vector-based cube)

```python
vcube = VCube(
    side_length=2,
    fill_color=BLUE_D,
    fill_opacity=1,
    stroke_width=0,
)
```

### Prism

```python
prism = Prism(width=3, height=2, depth=1, color=GREEN)
```

### Disk3D / Square3D

```python
disk = Disk3D(radius=1, color=BLUE)
sq = Square3D(side_length=2, color=RED)
```

### Dodecahedron

```python
dodec = Dodecahedron(fill_color=BLUE_E, fill_opacity=1)
```

## SGroup

Group for Surface objects (analogous to VGroup for VMobjects).

```python
from manimlib.mobject.types.surface import SGroup
group = SGroup(sphere, cube)
```

## VGroup3D

A VGroup with 3D defaults (depth test, shading, no joint).

```python
from manimlib.mobject.three_dimensions import VGroup3D
group = VGroup3D(
    *vmobjects,
    depth_test=True,
    shading=(0.2, 0.2, 0.2),
    joint_type="no_joint",
)
```

## 3D Axes with Surfaces

```python
class SurfacePlot(ThreeDScene):
    def construct(self):
        axes = ThreeDAxes(
            x_range=[-3, 3, 1],
            y_range=[-3, 3, 1],
            z_range=[-2, 2, 1],
        )
        axes.add_axis_labels()

        # Graph a function z = f(x, y) on the axes
        surface = axes.get_graph(
            lambda x, y: np.sin(x) * np.cos(y),
            color=BLUE_E,
            opacity=0.8,
        )

        self.add(axes, surface)
        self.play(self.frame.animate.reorient(-45, 70), run_time=3)
        self.wait()

        # Ambient camera rotation
        self.frame.add_ambient_rotation(angular_speed=3 * DEG)
        self.wait(10)
```

## Complete 3D Scene Example

```python
class ThreeDExample(ThreeDScene):
    def construct(self):
        # Setup
        axes = ThreeDAxes()
        sphere = Sphere(radius=1, color=BLUE, opacity=0.7)
        sphere.shift(UP * 2)

        mesh = SurfaceMesh(sphere, resolution=(21, 11))
        group = Group(sphere, mesh)

        # Add title fixed to camera frame
        title = Text("3D Sphere", font_size=48)
        title.fix_in_frame()
        title.to_corner(UL)

        self.add(axes, title)

        # Animate
        self.play(
            ShowCreation(sphere),
            ShowCreation(mesh),
            run_time=2,
        )
        self.wait()

        # Camera movement
        self.play(
            self.frame.animate.reorient(60, 50),
            run_time=3,
        )

        # Ambient rotation
        self.frame.add_ambient_rotation(angular_speed=5 * DEG)
        self.wait(5)
```
