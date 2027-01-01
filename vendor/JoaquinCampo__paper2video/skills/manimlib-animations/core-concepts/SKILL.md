# Core Concepts

## Scene Lifecycle

Every animation lives inside a `Scene` subclass. The entry point is `construct()`.

```python
from manimlib import *

class MyScene(Scene):
    def setup(self):
        """Called before construct(). Use for common setup in base classes."""
        pass

    def construct(self):
        """Main method -- put all animation logic here."""
        circle = Circle()
        self.add(circle)       # Add to scene instantly (no animation)
        self.play(FadeIn(circle))  # Animate into scene
        self.wait()            # Pause for default_wait_time (1.0s)
        self.wait(2)           # Pause for 2 seconds
        self.remove(circle)    # Remove instantly (no animation)
```

### Key Scene Methods

```python
# Adding/removing mobjects (instant, no animation)
self.add(*mobjects)           # Add to scene (renders on next frame)
self.remove(*mobjects)        # Remove from scene
self.clear()                  # Remove everything
self.bring_to_front(*mobs)    # Move to foreground
self.bring_to_back(*mobs)     # Move to background

# Playing animations
self.play(anim1, anim2, ...)       # Play animations simultaneously
self.play(anim, run_time=2)        # Override run_time for all anims
self.play(anim, rate_func=linear)  # Override rate function

# Waiting
self.wait()                          # Wait default_wait_time (1s)
self.wait(3)                         # Wait 3 seconds
self.wait_until(stop_condition)      # Wait until callable returns True

# State management
self.save_state()                    # Push scene state to undo stack
self.undo()                          # Restore previous state
self.redo()                          # Redo after undo

# Interactive development
self.embed()                         # Drop into IPython shell (window mode only)

# Utility
self.get_time()                      # Current scene time in seconds
self.add_sound("click.wav")          # Add sound effect at current time
```

## The .animate Syntax

The `.animate` property on any Mobject lets you turn any method call into an animation. It records method calls on a copy (the "target") and returns an `_AnimationBuilder` that `self.play()` understands.

```python
circle = Circle()
self.add(circle)

# These are equivalent:
self.play(circle.animate.shift(RIGHT))
self.play(circle.animate.set_fill(BLUE, opacity=0.5))
self.play(circle.animate.scale(2).shift(UP))  # Chain multiple methods!

# With animation parameters:
self.play(circle.animate.shift(RIGHT), run_time=2)
self.play(circle.animate.set_color(RED), rate_func=there_and_back)
```

### How it works internally

```python
# circle.animate.shift(RIGHT) is roughly equivalent to:
circle.generate_target()         # Creates circle.target as a copy
circle.target.shift(RIGHT)       # Applies method to the copy
MoveToTarget(circle)             # Animation that interpolates circle -> circle.target
```

### Important: .animate limitations

- Do NOT call `.animate` outside of `self.play()` -- it returns a builder, not an animation
- Methods called on `.animate` must return `self` (the mobject) -- most manimlib methods do
- You can chain multiple methods: `mob.animate.scale(2).shift(UP).set_color(RED)`

## Updaters

Updaters are functions attached to a mobject that run every frame. They are the key to dynamic, reactive animations.

### Basic updater

```python
# dt updater -- receives time delta each frame
mob.add_updater(lambda m, dt: m.rotate(dt * 30 * DEG))

# Non-dt updater -- called each frame without dt
mob.add_updater(lambda m: m.move_to(other_mob.get_center()))
```

### always_redraw

Recreates a mobject from scratch every frame. Most common pattern for labels, braces, and other derived objects.

```python
# Recreate a line every frame connecting two dots
line = always_redraw(lambda: Line(dot1.get_center(), dot2.get_center()))
self.add(line)

# Now animate dot1, and the line follows automatically
self.play(dot1.animate.shift(RIGHT * 3), run_time=2)
```

### always() and f_always()

```python
# always() -- call a method with fixed args every frame
always(label.next_to, circle, UP)
# Equivalent to: label.add_updater(lambda m: m.next_to(circle, UP))

# f_always() -- call a method with dynamically generated args every frame
f_always(label.set_value, tracker.get_value)
# Equivalent to: label.add_updater(lambda m: m.set_value(tracker.get_value()))
```

### always_shift / always_rotate

```python
# Continuously shift a mobject
always_shift(mob, direction=RIGHT, rate=0.5)  # 0.5 units/second rightward

# Continuously rotate
always_rotate(mob, rate=20 * DEG)  # 20 degrees/second
```

### Managing updaters

```python
mob.add_updater(func)            # Add an updater
mob.remove_updater(func)         # Remove specific updater
mob.clear_updaters()             # Remove all updaters
mob.suspend_updating()           # Temporarily pause all updaters
mob.resume_updating()            # Resume paused updaters
mob.has_updaters()               # Check if mob has any updaters
```

### Updaters and self.play()

Updaters run during `self.play()` and `self.wait()`. If a mobject is added to the scene and has updaters, they execute every frame.

```python
dot = Dot()
label = DecimalNumber(0)
label.add_updater(lambda m: m.next_to(dot, UP))
label.add_updater(lambda m: m.set_value(dot.get_center()[0]))

self.add(dot, label)
self.play(dot.animate.shift(RIGHT * 3), run_time=3)
# During the 3 seconds, label follows dot and shows its x-coordinate
```

## ValueTracker

`ValueTracker` is a non-visible Mobject that stores a numeric value. Because it is a Mobject, it can be animated with `self.play()`, and updaters on other mobjects can read its value.

```python
tracker = ValueTracker(0)  # Start at 0

# Read the value
tracker.get_value()        # Returns 0

# Set the value
tracker.set_value(5)

# Animate the value changing
self.play(tracker.animate.set_value(5), run_time=3)

# Use in updaters
number = DecimalNumber(0)
number.add_updater(lambda m: m.set_value(tracker.get_value()))

self.add(number)
self.play(tracker.animate.set_value(10), run_time=3)
# number smoothly counts from 0 to 10
```

### ValueTracker variants

```python
ValueTracker(0)                   # Standard float tracker
ComplexValueTracker(1 + 2j)       # Complex number tracker
ExponentialValueTracker(1.0)      # Stores log(value); interpolation is multiplicative
```

### Common ValueTracker pattern with graph tracing

```python
axes = Axes(x_range=[-3, 3], y_range=[-2, 5])
graph = axes.get_graph(lambda x: x**2)

t = ValueTracker(-3)

dot = always_redraw(lambda: Dot(axes.i2gp(t.get_value(), graph), color=YELLOW))
v_line = always_redraw(lambda: axes.get_v_line_to_graph(t.get_value(), graph))

self.add(axes, graph, dot, v_line)
self.play(t.animate.set_value(3), run_time=5)
```

## Rate Functions

Rate functions control the easing/timing of animations. They map `[0, 1] -> [0, 1]`.

```python
from manimlib import *

# Built-in rate functions:
smooth          # Default. Smooth start and end (cubic bezier-like). Zero 1st and 2nd derivatives at endpoints.
linear          # Constant speed, no easing
rush_into       # Starts smooth, rushes into the end
rush_from       # Rushes from start, ends smooth
slow_into       # Slows down approaching the end (sqrt curve)
double_smooth   # Smooth in first half, smooth in second half
there_and_back  # Goes to 1 at t=0.5, back to 0 at t=1
there_and_back_with_pause  # Same but pauses at the peak
running_start   # Pulls back slightly before going forward
overshoot       # Overshoots past 1 before settling
wiggle          # Oscillates (for WiggleOutThenIn)
lingering       # Gets to 1 quickly then lingers
exponential_decay  # Approaches 1 exponentially

# Utility to create custom rate functions:
squish_rate_func(smooth, 0.3, 0.7)  # Only active between t=0.3 and t=0.7
not_quite_there(smooth, 0.7)        # Only goes to 70% of the way
```

### Using rate functions

```python
self.play(FadeIn(mob), rate_func=linear)
self.play(mob.animate.shift(RIGHT), rate_func=rush_into, run_time=2)
self.play(
    Indicate(mob, rate_func=there_and_back),
    run_time=1.5,
)
```

## Temp Context Managers

```python
# Skip animations (useful for jumping to a specific point during development)
with self.temp_skip():
    self.play(ShowCreation(circle))  # This is skipped instantly

# Temporarily show progress bar
with self.temp_progress_bar():
    self.play(long_animation)

# Temporarily record to file while in interactive window mode
with self.temp_record():
    self.play(some_animation)
```

## turn_animation_into_updater

Convert any animation into a continuous updater. Useful for looping effects.

```python
from manimlib.mobject.mobject_update_utils import turn_animation_into_updater, cycle_animation

# Play animation once as an updater
turn_animation_into_updater(ShowCreation(path))

# Loop an animation forever
cycle_animation(ShowPassingFlash(path.copy(), time_width=0.3, run_time=2))
```
