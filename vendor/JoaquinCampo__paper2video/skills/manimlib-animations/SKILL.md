# ManimGL (3b1b's manimlib) Animation Skill

This skill covers manimlib -- Grant Sanderson's (3Blue1Brown) ManimGL library for creating mathematical animations rendered via OpenGL. This is NOT the community Manim (manim-ce); it is the version at `manimlib/`.

## Mental Model

Every manimlib scene follows this pattern:

```python
from manimlib import *

class MyScene(Scene):
    def construct(self):
        # 1. Create Mobjects (mathematical objects)
        circle = Circle(radius=2, color=BLUE)
        label = Text("Hello")

        # 2. Position them
        label.next_to(circle, UP)

        # 3. Animate them into the scene
        self.play(ShowCreation(circle), Write(label))

        # 4. Wait (holds the frame)
        self.wait()

        # 5. Animate changes
        self.play(circle.animate.set_fill(BLUE, opacity=0.5))

        # 6. Animate out
        self.play(FadeOut(circle), FadeOut(label))
```

Run with: `manimgl file.py MyScene`

## Key Constants

```python
# Frame dimensions (default 1920x1080 -> 16:9)
FRAME_WIDTH = 14.22   # ~14.22 units wide (depends on resolution)
FRAME_HEIGHT = 8.0    # 8 units tall

# Directions (3D numpy arrays)
UP, DOWN, LEFT, RIGHT, ORIGIN
UL, UR, DL, DR          # Diagonals (e.g. UL = UP + LEFT)
IN, OUT                  # Z-axis directions
X_AXIS, Y_AXIS, Z_AXIS

# Buffers
SMALL_BUFF = 0.1
MED_SMALL_BUFF = 0.25
MED_LARGE_BUFF = 0.5
LARGE_BUFF = 1.0

# Angles
PI = np.pi
TAU = 2 * PI
DEG = TAU / 360      # Multiply degrees: 30 * DEG
DEGREES = DEG         # Alias
```

## Sub-skills Reference

| Sub-skill | Path | Covers |
|-----------|------|--------|
| **[PP Brand](./brand/SKILL.md)** | `brand/` | **PP's "warm premium" visual identity: amber/lavender palette, warm dark background, DM Sans typography, glow effects, title card template, PPScene base class. Always apply this on top of the craft principles.** |
| **[Cinematography](./cinematography/SKILL.md)** | `cinematography/` | **The craft of 3b1b-quality animation: visual continuity, liveness, spatial metaphors, pacing, layered timing, focus management. Read this first.** |
| **[Aesthetic](./aesthetic/SKILL.md)** | `aesthetic/` | **3b1b's production visual style (reference): black background, color system, value_to_color, typography, backstroke, opacity conventions. Extracted from actual `custom_config.yml`.** |
| **[ML Visuals](./ml-visuals/SKILL.md)** | `ml-visuals/` | **ML-specific visual vocabulary: neural networks (dots+connections), weight matrices, embeddings, architecture blocks, attention arcs, pipelines, training curves. Code from `3b1b/videos/_2024/transformers/`.** |
| [Core Concepts](./core-concepts/SKILL.md) | `core-concepts/` | Scene lifecycle, .animate, updaters, ValueTracker, rate functions |
| [Mobjects](./mobjects/SKILL.md) | `mobjects/` | Text, Tex, geometry, coordinate systems, numbers, layout, 3D, etc. |
| [Animations](./animations/SKILL.md) | `animations/` | Creation, fading, transforms, matching, indication, composition, movement |
| [Positioning](./positioning/SKILL.md) | `positioning/` | Absolute/relative positioning, sizing, arrangement, coordinate conversion |
| [Styling](./styling/SKILL.md) | `styling/` | Colors, stroke, fill, text styling, VMobject specifics |
| [3D Scenes](./three-d/SKILL.md) | `three-d/` | ThreeDScene, camera control, surfaces, 3D primitives, lighting |
| [Patterns](./patterns/SKILL.md) | `patterns/` | Common 3b1b animation patterns, idioms, and anti-patterns (20+ patterns including 3b1b source code extracts) |
| [Running](./running/SKILL.md) | `running/` | CLI flags, config, interactive mode, embed() |

## Import

Every manimlib script starts with:

```python
from manimlib import *
```

This imports all constants, all mobject classes, all animation classes, all utility functions, and the Scene classes.

## Scene Classes

- `Scene` -- the standard 2D scene
- `ThreeDScene` -- sets up depth testing, default camera angles (-30, 70 degrees), 4x multisampling

## Architecture Notes

- All visible objects inherit from `Mobject` (mathematical object)
- `VMobject` (vectorized mobject) is the most common subclass -- uses bezier curves
- `Surface` is the base for 3D surface objects
- `PMobject` / `DotCloud` are point-based mobjects
- Animations operate on Mobjects by interpolating between states
- The `.animate` property creates an `_AnimationBuilder` that records method calls and produces a `_MethodAnimation` (a `MoveToTarget` variant)
