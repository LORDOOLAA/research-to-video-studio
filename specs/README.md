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
- **A behaviour** is named after the rule it enforces. `live_count` means "equals what
  is on screen", so a reader learns the rule by reading the scene.
- **Cue** is the only function a binding may call besides arithmetic: `cue('a02',
  'move')` is the moment the word is spoken, corrected for the fade.

## Status

`learning-world.spec.json` expands to the reference act: 177 objects, the same ids, the
same positions, the same 19.8333 s. One systematic difference remains, in when a group
arrives: the spec spreads a stagger across the whole window, the hand-written builder
stopped one step short, so the last climbing column arrives up to 0.6 s earlier in the
old act. The spec's convention is the one to keep; the reference act is regenerated
from it.
