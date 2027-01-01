# PP Brand — Warm Premium

This is the visual identity for PP (Puesta a Pento) animations. It builds on 3b1b's craft principles but establishes a distinct "warm premium" aesthetic — rich, elegant, and engineering-forward.

The vibe: **a late-night keynote at a top-tier ML conference, not a YouTube math lecture.**

---

## The Palette

### Philosophy

Where 3b1b is cool and clinical (blue/teal on pure black), PP is **warm and rich**. Every color has a warm undertone. The hero color is **amber gold** — it says "insight, value, the thing worth paying attention to."

### Color Definitions

```python
# ── PP Brand Palette ──────────────────────────────────────────────
# Background
BG_DEEP       = "#0D0B10"   # Very dark purple-black (warm)
BG_SURFACE    = "#1A1620"   # Elevated surface (cards, blocks)
BG_ELEVATED   = "#241F2C"   # Highest elevation (tooltips, popups)

# Primary — Warm Amber Gold (the hero color)
AMBER         = "#D4A039"   # Primary amber
AMBER_LIGHT   = "#F0C95C"   # Active/highlight state
AMBER_DARK    = "#A07828"   # Muted amber for subtle use
AMBER_GLOW    = "#D4A039"   # Same hue, used with opacity for glows

# Secondary — Soft Lavender (the cool complement)
LAVENDER      = "#8B7EC8"   # Secondary accent
LAVENDER_LIGHT = "#AEA3DC"  # Lighter variant
LAVENDER_DARK = "#6A5FA0"   # Darker variant

# Semantic
POSITIVE      = "#6BAF6E"   # Sage green — success, enabled, good
NEGATIVE      = "#C75D4A"   # Warm terracotta — error, blocked, bad
WARNING       = "#E8A838"   # Amber-orange for caution

# Text
TEXT_PRIMARY   = "#F0E6D8"   # Warm off-white (NOT pure white)
TEXT_SECONDARY = "#9A8F82"   # Warm grey for annotations
TEXT_MUTED     = "#5A5260"   # Warm dark grey for de-emphasized

# Structure
STROKE_PRIMARY = "#F0E6D8"  # Same as text primary
STROKE_DIM     = "#3A3240"  # Warm dark grey for grid lines, borders
STROKE_SUBTLE  = "#2A2430"  # Very subtle structure lines

# Weight Value Colors (replaces 3b1b's blue/red)
WEIGHT_POS_LO  = "#5A4A20"  # Low positive — dark amber
WEIGHT_POS_HI  = "#F0C95C"  # High positive — bright amber
WEIGHT_NEG_LO  = "#4A2828"  # Low negative — dark rose
WEIGHT_NEG_HI  = "#C75D4A"  # High negative — terracotta
```

### Quick Comparison

| Role | 3b1b | PP Brand |
|------|------|----------|
| Background | `#000000` pure black | `#0D0B10` warm near-black |
| Primary accent | `BLUE_C` `#58C4DD` | `AMBER` `#D4A039` |
| Secondary | `TEAL` `#5CD0B3` | `LAVENDER` `#8B7EC8` |
| Text | `#FFFFFF` pure white | `#F0E6D8` warm off-white |
| Positive | `GREEN` `#83C167` | `#6BAF6E` sage green |
| Negative | `RED` `#FC6255` | `#C75D4A` warm terracotta |
| Structure | `GREY_A` `#DDDDDD` | `#F0E6D8` warm cream |
| Weight positive | Blue gradient | Amber gradient |
| Weight negative | Red gradient | Rose/terracotta gradient |

---

## Typography

### Font Stack

```python
# Primary font — geometric sans-serif, clean but warm
# Install: brew install --cask font-dm-sans (or use system fallback)
PP_FONT = "DM Sans"           # Headlines, labels
PP_FONT_MONO = "JetBrains Mono"  # Code, technical annotations

# Math — still LaTeX (Computer Modern), no way around it and it looks great
# Tex() uses CM by default which is perfect
```

### Applying Fonts

Option 1 — In `custom_config.yml`:

```yaml
style:
  font: "DM Sans"
  background_color: "#0D0B10"
```

Option 2 — Per-text override:

```python
# Standard label
Text("ATTENTION", font="DM Sans", font_size=36, color=TEXT_PRIMARY)

# Code/technical
Text("make_recsys_attn_mask()", font="JetBrains Mono", font_size=20, color=TEXT_SECONDARY)

# Math — always Tex, no font override needed
Tex(R"Q K^T / \sqrt{d_k}", font_size=42)
```

### Size Hierarchy

| Level | Size | Usage |
|-------|------|-------|
| Title | 64-80 | Scene title, act headers |
| Heading | 36-48 | Section labels, block titles |
| Body | 24-30 | Explanations, descriptions |
| Label | 18-22 | Annotations, dimension labels |
| Code | 16-18 | Code snippets, technical refs |

---

## The PP value_to_color

Replace 3b1b's blue/red diverging scheme with our amber/terracotta:

```python
def pp_value_to_color(value, max_value=10.0):
    """PP brand diverging color: amber for positive, rose for negative."""
    alpha = min(abs(value) / max_value, 1.0)
    if value >= 0:
        return interpolate_color(WEIGHT_POS_LO, WEIGHT_POS_HI, alpha)
    else:
        return interpolate_color(WEIGHT_NEG_LO, WEIGHT_NEG_HI, alpha)
```

---

## Background Treatment

### Not Pure Black

The PP background is `#0D0B10` — a very dark purple-black with warmth. This is subtle but critical: it makes the whole frame feel richer than a flat black void.

```python
class PPScene(Scene):
    """Base class for PP-branded scenes."""
    def setup(self):
        self.camera.background_rgba = hex_to_rgba(BG_DEEP)
```

### Surface Elevation (Optional)

For architecture blocks that need to "float" above the background:

```python
# Level 1 surface (cards, containers)
block.set_fill(BG_SURFACE, 0.95)   # #1A1620
block.set_stroke(STROKE_DIM, 1.5)  # #3A3240

# Level 2 surface (focused element, tooltip)
block.set_fill(BG_ELEVATED, 0.95)  # #241F2C
block.set_stroke(AMBER_DARK, 1.5)  # #A07828
```

---

## Signature Elements

### 1. Amber Glow on Key Elements

The warm premium signature: a subtle amber glow behind the most important element on screen.

```python
def add_amber_glow(mobject, glow_radius=0.5, opacity=0.15):
    """Add a warm amber glow behind a mobject."""
    glow = mobject.copy()
    glow.set_stroke(AMBER_GLOW, width=glow_radius * 20, opacity=opacity)
    glow.set_fill(opacity=0)
    return VGroup(glow, mobject)

# Usage
key_equation = Tex(R"Q K^T / \sqrt{d_k}", font_size=48)
key_equation = add_amber_glow(key_equation, glow_radius=0.3, opacity=0.1)
```

### 2. Backstroke — Warm, Not Black

```python
# 3b1b uses: set_backstroke(BLACK, 3)
# PP brand uses the deep background color:
label.set_backstroke(BG_DEEP, 4)
```

### 3. Section Divider

A thin amber line that slides across to mark act transitions:

```python
def section_transition(scene, from_direction=LEFT):
    """Amber line sweeps across, marking a new section."""
    line = Line(
        UP * FRAME_HEIGHT / 2, DOWN * FRAME_HEIGHT / 2,
        stroke_color=AMBER,
        stroke_width=2,
        stroke_opacity=0.6,
    )
    line.move_to(from_direction * FRAME_WIDTH)
    scene.play(
        line.animate.move_to((-from_direction) * FRAME_WIDTH),
        run_time=0.6,
        rate_func=rush_into,
    )
    scene.remove(line)
```

### 4. PP Title Card Template

```python
def pp_title_card(scene, title_text, subtitle_text, source_text=None):
    """Standard PP opening title card."""
    title = Text(title_text, font_size=72, color=TEXT_PRIMARY)
    title.set_backstroke(BG_DEEP, 5)

    # Amber underline
    underline = Line(LEFT * 3, RIGHT * 3, stroke_color=AMBER, stroke_width=3)
    underline.next_to(title, DOWN, buff=0.15)

    subtitle = Text(subtitle_text, font_size=28, color=TEXT_SECONDARY)
    subtitle.next_to(underline, DOWN, buff=0.3)

    elements = [title, underline, subtitle]

    if source_text:
        source = Text(source_text, font="JetBrains Mono", font_size=18, color=TEXT_MUTED)
        source.next_to(subtitle, DOWN, buff=0.2)
        elements.append(source)

    scene.play(Write(title), run_time=1.2)
    scene.play(ShowCreation(underline), run_time=0.4)
    scene.play(FadeIn(subtitle, shift=UP * 0.15))
    if source_text:
        scene.play(FadeIn(source, shift=UP * 0.1))
    scene.wait(1.5)

    return VGroup(*elements)
```

---

## Architecture Block — PP Style

```python
def pp_titled_box(
    title_text,
    width=None,
    height=None,
    accent_color=AMBER,
    font_size=30,
    x_pad=0.6,
    y_pad=0.6,
):
    """PP-branded architecture block — warm surface with accent top border."""
    title = Text(title_text, font_size=font_size, color=TEXT_PRIMARY)
    title.set_backstroke(BG_SURFACE, 3)

    box_w = (width or title.get_width()) + x_pad
    box_h = (height or title.get_height()) + y_pad
    box = RoundedRectangle(
        width=box_w, height=box_h,
        corner_radius=0.15,
    )
    box.set_fill(BG_SURFACE, 0.95)
    box.set_stroke(STROKE_DIM, 1.5)

    # Accent top edge — thin amber line at the top of the box
    accent_line = Line(
        box.get_corner(UL) + RIGHT * 0.15,
        box.get_corner(UR) + LEFT * 0.15,
        stroke_color=accent_color,
        stroke_width=2.5,
    )

    title.next_to(box.get_top(), DOWN, buff=MED_SMALL_BUFF)

    result = VGroup(box, accent_line, title)
    result.box = box
    result.title = title
    result.accent = accent_line
    return result
```

---

## PP Color Mapping for Common Roles

```python
# When building ML diagrams, use these instead of 3b1b defaults:
PP_ROLES = {
    "query":     AMBER_LIGHT,   # Queries — bright amber
    "key":       LAVENDER,      # Keys — soft lavender
    "value":     POSITIVE,      # Values — sage green
    "context":   LAVENDER_DARK, # User context / history
    "candidate": AMBER,         # Candidates / targets
    "blocked":   NEGATIVE,      # Masked / blocked paths
    "enabled":   POSITIVE,      # Active / allowed paths
    "structure": STROKE_DIM,    # Grid lines, borders
    "annotation": TEXT_MUTED,   # Side notes, references
}
```

---

## Full Scene Template

```python
from manimlib import *

# ── PP Brand Colors ────────────────────────────────────────
BG_DEEP        = "#0D0B10"
BG_SURFACE     = "#1A1620"
AMBER          = "#D4A039"
AMBER_LIGHT    = "#F0C95C"
AMBER_DARK     = "#A07828"
LAVENDER       = "#8B7EC8"
LAVENDER_DARK  = "#6A5FA0"
POSITIVE       = "#6BAF6E"
NEGATIVE       = "#C75D4A"
TEXT_PRIMARY    = "#F0E6D8"
TEXT_SECONDARY  = "#9A8F82"
TEXT_MUTED      = "#5A5260"
STROKE_DIM     = "#3A3240"


class PPScene(Scene):
    """Base class for all PP presentations."""

    def setup(self):
        # Set warm dark background
        self.camera.background_rgba = [
            int(BG_DEEP[1:3], 16) / 255,
            int(BG_DEEP[3:5], 16) / 255,
            int(BG_DEEP[5:7], 16) / 255,
            1.0,
        ]


class MyPresentation(PPScene):
    def construct(self):
        # Title card
        title = Text("Topic Name", font_size=72, color=TEXT_PRIMARY)
        title.set_backstroke(BG_DEEP, 5)
        underline = Line(LEFT * 3, RIGHT * 3, stroke_color=AMBER, stroke_width=3)
        underline.next_to(title, DOWN, buff=0.15)

        self.play(Write(title), run_time=1.2)
        self.play(ShowCreation(underline), run_time=0.4)
        self.wait(1.5)

        # ... rest of presentation
```

---

## Do's and Don'ts

**DO:**
- Use `TEXT_PRIMARY` (`#F0E6D8`) for text — never pure `WHITE`
- Use `BG_SURFACE` for card fills — never `GREY_D`
- Use `AMBER` as the first color the viewer sees in each act
- Use `set_backstroke(BG_DEEP, 4)` — never `BLACK`
- Use the amber glow sparingly — only on the 1-2 most important elements

**DON'T:**
- Use 3b1b's `BLUE_C`, `TEAL`, `YELLOW` as primary colors — they're not yours
- Use pure `WHITE` or pure `BLACK` — always warm variants
- Use more than 3 colors in a single frame (amber + lavender + one semantic)
- Overuse glow effects — premium means restraint
