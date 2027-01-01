# 3b1b Production Aesthetic

This skill covers the specific visual style that makes 3Blue1Brown animations instantly recognizable. These settings and conventions are extracted from Grant Sanderson's actual `custom_config.yml` and production code in `3b1b/videos`.

---

## Production Config

3b1b overrides manimlib defaults with these critical settings:

```yaml
# custom_config.yml (from 3b1b/videos repo)
style:
  background_color: "#000000"    # Pure black, NOT the default #333333
  saturation: 1.5                # 50% more saturated than raw hex values
  font: "CMU Serif"              # Computer Modern — the LaTeX typeface
  text_alignment: "CENTER"
```

**Why this matters:** The "warm cream on dark" look comes from `GREY_A` (`#DDDDDD`) strokes against pure black, boosted by 1.5x saturation. Without `background_color: "#000000"`, you get the grey default which looks completely different.

### Applying in your scenes

Option 1 — Create a `custom_config.yml` next to your scene file:

```yaml
style:
  background_color: "#000000"
```

Option 2 — Set in scene `construct`:

```python
class MyScene(Scene):
    def construct(self):
        self.camera.background_rgba = [0, 0, 0, 1]
        # ... rest of scene
```

---

## Color System

### Semantic Color Assignments

3b1b uses color **consistently** to encode meaning across an entire video. These are the conventions from the transformer series:

| Semantic Role | Color | Constant | Hex |
|---|---|---|---|
| Queries | Yellow | `YELLOW` | `#FFFF00` |
| Keys | Teal | `TEAL` | `#5CD0B3` |
| Values | Red | `RED` | `#FC6255` |
| Positive weights | Blue gradient | `BLUE_E` → `BLUE_B` | `#1C758A` → `#9CDCEB` |
| Negative weights | Red gradient | `RED_E` → `RED_B` | `#CF5044` → `#FF8080` |
| Architecture blocks | Dark grey | `GREY_D` | `#444444` |
| Block labels | White | `WHITE` | `#FFFFFF` |
| Structure/strokes | Light grey | `GREY_A` | `#DDDDDD` |
| Brackets | Medium grey | `GREY_B` | `#BBBBBB` |
| Neutral data | Grey-white | `GREY_C` → `WHITE` | `#888888` → `#FFFFFF` |
| Attention arcs | Warm gold | `random_bright_color(hue_range=(0.1, 0.3))` | Varies |
| Token backgrounds | Random hue | `random_bright_color(hue_range=(0.5, 0.6))` | Varies |

### The value_to_color Pattern

3b1b maps numeric values to a diverging blue-red color scale. This is the core pattern for any matrix/weight visualization:

```python
def value_to_color(
    value,
    low_positive_color=BLUE_E,    # #1C758A
    high_positive_color=BLUE_B,   # #9CDCEB
    low_negative_color=RED_E,     # #CF5044
    high_negative_color=RED_B,    # #FF8080
    min_value=0.0,
    max_value=10.0,
):
    alpha = clip(float(inverse_interpolate(min_value, max_value, abs(value))), 0, 1)
    if value >= 0:
        colors = (low_positive_color, high_positive_color)
    else:
        colors = (low_negative_color, high_negative_color)
    return interpolate_color_by_hsl(*colors, alpha)
```

Usage: any cell/dot/line representing a numeric weight uses this mapping.

### The 3b1b Colormap

For heatmaps and surface coloring:

```python
COLORMAP_3B1B = [BLUE_E, GREEN, YELLOW, RED]
# = ["#1C758A", "#83C167", "#FFFF00", "#FC6255"]
# Access via: get_color_map("3b1b_colormap")
```

### random_bright_color for Variety

When many objects need distinct but harmonious colors (token backgrounds, attention arcs):

```python
from manimlib import random_bright_color

# Warm gold attention arcs
color = random_bright_color(hue_range=(0.1, 0.3))

# Cool token backgrounds
color = random_bright_color(hue_range=(0.5, 0.6))

# Full signature:
random_bright_color(
    hue_range=(0.0, 1.0),
    saturation_range=(0.5, 0.8),
    luminance_range=(0.5, 1.0),
)
```

---

## Typography

### Font Hierarchy

| Context | Class | Font | Size |
|---|---|---|---|
| Main equations | `Tex(R"...")` | Computer Modern (LaTeX) | 42-72 |
| Title text | `Text("...", font_size=72)` | CMU Serif (config) | 60-96 |
| Block labels | `Text("ATTENTION", font_size=36)` | CMU Serif | 30-48 |
| Annotations | `Text("...", font_size=24)` | CMU Serif | 20-30 |
| Code | `Text("...", font="Menlo", font_size=16)` | Monospace | 14-20 |

### Backstroke — The #1 Text Readability Trick

**Every** text element over a non-trivial background gets backstroke:

```python
label = Text("ATTENTION", font_size=36)
label.set_backstroke(BLACK, 5)  # Black outline behind text

# Also works on Tex
equation = Tex(R"Q K^T / \sqrt{d_k}")
equation.set_backstroke(BLACK, 3)
```

Without backstroke, text over colored blocks, matrices, or surfaces becomes unreadable. This is the single most common styling call in 3b1b's code.

### ALL CAPS for Architecture Labels

Component labels are always uppercase:

```python
Text("ATTENTION", font_size=36)
Text("EMBED", font_size=30)
Text("MULTILAYER PERCEPTRON", font_size=36)
Text("SPARSE LINEAR PROBE", font_size=24)
```

---

## Stroke and Fill Conventions

### Default Strokes

```python
# Structure lines (axes, borders, connections)
line.set_stroke(GREY_A, width=1)     # Thin structural

# Important connections
arrow.set_stroke(WHITE, width=2)      # Clear arrows

# Neural network connections — variable width encodes weight magnitude
line.set_stroke(
    color=value_to_color(weight),
    width=3 * abs(weight) / max_weight,
)
```

### Opacity for Focus Management

3b1b uses opacity to direct attention. Active elements are full opacity; context fades:

```python
# Active/focused element
element.set_opacity(1.0)

# Supporting context (still visible but not primary)
context.set_opacity(0.35)

# Architecture block fill
block.set_fill(GREY_D, opacity=0.75)

# Faded previous step
old_step.animate.set_opacity(0.25)
```

### The "Warm Cream" Appearance Explained

The distinctive warm cream look is NOT a special color — it's the interaction of:

1. `GREY_A` (`#DDDDDD`) default stroke against pure `#000000` black
2. 1.5x saturation multiplier pushing all colors warmer
3. `GREY_B` (`#BBBBBB`) for secondary structure
4. `GOLD_A` (`#F7C797`) when explicitly warm tones are needed

If your animations look "cold" or "clinical," check:
- Is your background pure black?
- Are you using `GREY_A`/`GREY_B` for structural elements (not `WHITE`)?
- Are you using `GOLD` family colors for warm accents?

---

## Shading for 3D Elements

Architecture blocks in 3b1b use subtle 3D shading:

```python
block = Cube(color=GREY_D, opacity=0.75)
block.set_shading(0.5, 0.5, 0.0)  # ambient, diffuse, specular
block.deactivate_depth_test()
block.sort(lambda p: np.dot(p, [-1, 1, 1]))  # Face sorting for correct rendering
```

For 2D scenes using VCube (2.5D look):

```python
block = VCube(fill_color=GREY_D, fill_opacity=0.5)
block.sort(lambda p: p[2])
block[-1].set_fill(opacity=0)  # Hide back face
block.set_stroke(GREY_B, 2, 0.25, behind=False)
block.set_shading(0.25, 0.25, 0.5)
```
