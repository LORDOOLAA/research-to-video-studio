# The act spec

A scene as a declaration. The rules this format is held to, in the words they were
set in:

1. **A data contract, not an API.** Versioned JSON with a schema, no callbacks, no
   per-scene code. A format that requires running code is a plugin system for one
   codebase.
2. **Shared semantics, not shared syntax.** Two implementations must agree what a
   `rect` is, what `born` means, that `space: screen` never enters the camera
   transform, and that a transition is a property change on an existing object. The
   risk is not that they disagree about spelling; it is that they disagree about what
   a transition *is*.
3. **Timing is derived, not declared.** The spec carries the narration artifact and a
   policy (lead, dwell, frames per second, fade) and each implementation derives the
   clock. Absolute times in a spec drift the first time a read is re-recorded.
4. **The cheap rejections run on the spec, before pixels.** Provenance, cue
   resolution, the space rule and the tone rule are checkable on the declaration, so a
   bad scene is rejected in milliseconds and only a passing declaration is rendered.
5. **The acceptance test is a port, not an opinion.** The format is proven when two
   kits generate the same act from the same spec and the frames agree within a stated
   tolerance.
6. **A person who does not write Python can read it, and disagree with it.** If a
   scene cannot be reviewed as a declaration, the work has moved rather than gone.

## The vocabulary

```json
{
  "spec_version": 1,
  "id": "learning-world",
  "grid": {"x": 300, "bottom": 1240, "cell": 70, "gap": 12},
  "palette": {"ink": "#1B1B19", "accent": "#C2452D"},
  "data": {"heights": [6, 6, 6, 7], "synthetic": true, "note": "what this is"},
  "timing": {"lead_s": 0.4, "fps": 30, "dwell_s": {"a01": 1.32}},
  "behaviours": {"cells_lit": {"kind": "live_count", "id_prefix": "cell_",
                               "rule": "a counter equals what is on screen"}},
  "derived": {"plateau": {"kind": "plateau", "over": "heights"}},
  "collections": {
    "cells": {"over": "heights", "as": "col", "rows": "heights[col]", "as_row": "row"}
  },
  "objects": [
    {"id": "cell_{col}_{row}", "kind": "rect", "in": "cells",
     "x": "grid.x + col * (grid.cell + grid.gap)",
     "y": "grid.bottom - (row + 1) * (grid.cell + grid.gap)",
     "w": "grid.cell", "h": "grid.cell", "fill": "palette.accent",
     "stagger": {"from": "0.30", "to": "cue('a01', 'most')", "stagger_by": "col"},
     "source": "cell {col},{row}"}
  ],
  "camera": [{"t": 0.0, "x": 1150, "y": 780, "zoom": 0.86}]
}
```

- **A collection** is a list of contexts: `repeat` a count, or go `over` the data; add
  `rows` for a collection of collections ("one cell per row of each column") and
  `where` to split one collection into groups.
- **A binding** is a string that parses and mentions a name the spec defines. Anything
  else is a literal, so a non-programmer never needs quoting rules.
- **A derived form** is a named list or number: `each`, `running_total`, `plateau`,
  `count`. These are the shapes that would otherwise be a loop in a builder.
- **A stagger** says when a group arrives: `from`, `to`, and optionally `stagger_by`,
  so a column of cells arrives together while the columns arrive in turn.
- **A provenance block** gives every datum a class and a locator. A datum with no
  provenance refuses expansion, because a number on screen that cannot be traced is the
  failure the pipeline exists to prevent.
- **A behaviour** is named after the rule it enforces. `live_count` means "equals what
  is on screen", so a reader learns the rule by reading the scene; `value_of` shows a
  datum through a format, so the number can be checked against the data beside it.
- **Cue** is the only function a binding may call besides arithmetic: `cue('a02',
  'move')` is the moment the word is spoken, corrected for the fade.

## What it cost

The estimate before the port was three to five days. The port took one sitting. The
reason is worth recording for anyone deciding whether to build a spec for something
else: **collections and bindings are the load-bearing part, and everything after them
is smaller.** Repetition over data and expressions over names removed nearly all of the
arithmetic; stagger, layout, provenance and the behaviours are each an afternoon on top
of that. Pay for the collection vocabulary once and the rest is detail.

## Status

`learning-world.spec.json` expands to the reference act: 177 objects, the same ids, the
same positions, the same 19.8333 s. One systematic difference remains, in when a group
arrives: the spec spreads a stagger across the whole window, the hand-written builder
stopped one step short, so the last climbing column arrives up to 0.6 s earlier in the
old act. The spec's convention is the one to keep; the reference act is regenerated from it by
`examples/learning-world/build_from_spec.py`, and `build_act.py` stays next door as the
hand-built implementation to diff against.

**Frame comparison against the hand-built render** (1920x1080, 595 frames, the same
narration): **472 of 595 frames agree within 1/255 mean difference.** The first frame
that differs is 12.70 s and the last is 17.57 s - the climb window, and nowhere else -
with a worst mean difference of 3.40/255 (1.3%) at 16.40 s. That is the stagger defect
and nothing else: the pictures agree everywhere the defect does not reach.
