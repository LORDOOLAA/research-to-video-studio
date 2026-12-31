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

## The test to apply to every rule in this format

**What has to be true for this rule to work, and does the scene guarantee it or does it
merely happen to hold?**

The worked example is a counter defined by an id prefix. It is right today only because
a cell's birth time and its lighting time coincide; the first act where a cell waits
before it lights breaks it silently. It is a predicate on time now, over named
collections, so the rule depends on the scene saying what it counts rather than on two
facts happening to line up.

A second example, from the other implementation: a stagger with no `stagger_by` gave
every member the same birth time, which put a frontier dot ahead of the fill it
describes. The field is required now, and its absence is an error rather than a default
that does the wrong thing quietly.

## Why declare a scene at all

The studio's legibility check refused a declaration whose subtitle the curve ran through,
**before any frame existed**, naming the percentage covered at nine sample times. A
composition fault caught in data costs nothing; the same fault caught in a render costs
an afternoon. That is the case for declaring scenes rather than coding them, and it is
the case for running the cheap checks on the declaration rather than on the output.

**The declaration is the truth.** A palette in the spec wins over the channel identity,
which is only a default: a spec that sets a dark ground and gets cream is a spec that does
not describe the scene.

## Numbers: the ledger line

A number on screen is either derived from traced data by a binding, or it names a ledger
row. There is no third case for a figure about the subject.

Side by side, from the descent scene:

```json
"y": "300 + loss[i] * 900"                          // derived from traced data
"size": 84                                          // geometry the designer chose
"label": {"value": 48, "claim": "48-percent"}        // a figure, naming its ledger row
```

The line is drawn at the purpose of the number, not its type. A figure about the subject
needs a ledger row; a stroke width, a type size or a camera zoom is the designer's, and
demanding a row for a stroke width produces a rule that gets switched off in a week. The
refusal names the field, the value, and which class it thinks the number belongs to, so a
wrong guess is easy to argue with.

## Property names are canonical, renderers map them

The spec's property names are the contract: `x`, `y`, `r`, `width`, `points`. Each renderer
maps them to whatever its drawing layer calls them - SVG wants `cx` and `cy` for a circle -
and a property name the renderer does not understand is a build failure that lists the
valid names for that kind. It is not a name to ignore. A circle given `x` was drawn at the
origin with every number correct and every check passing.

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
- **Keyframes.** A property may be a list of `[time, value]` pairs instead of a single
  from/to, and either side may be a binding. A from/to pair is the two-keyframe case, so
  there is one mechanism and not two. This is what makes a travelling object expressible:
  before it, a property could only interpolate between two states, and a ball rolling
  down a curve could not be declared at all.
- **A singleton** needs no collection. An object with no `in` is a collection of one.
- **A polyline** is one object whose points come from a collection:
  `{"kind": "polyline", "in": "points", "x": "...", "y": "..."}`. It is one thing for
  provenance, identity and hashing, however many segments it draws, and it stays
  declarative because its points are a collection rather than a literal coordinate list.
  It is designed to be transitionable - a draw-on would be a keyframe on a `draw`
  property from 0 to 1 - but the draw-on itself is not built, because no declaration has
  asked for it.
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

## Next (queued, in this order)

1. **The related-list check.** Where a declaration relates two lists - cues to points,
   members to axis values - the relation must be checked. The descent scene declared
   fourteen word-keyed positions for a curve of twelve points, so the weight left its own
   path at the end and nothing noticed: a follower with more keyframes than there are
   things to follow is not obviously wrong. A follower must have one keyframe per point
   and no more, and the refusal says how many of each it found.
2. **A polyline says whether its points are shape or data.** The loss curve's points are
   the loss values, so they encode a claim; they are exempt from the ledger rule only
   because they sit on a property that is usually geometry. Shape needs no ledger row -
   borders, arrows, rules. Data must be derived from traced data or name a claim, like any
   other figure. One field, checkable, and the exemption becomes a decision the
   declaration makes rather than one the format assumes.

## The expansion is not committed

An act is derivable from its spec and its narration, so the expanded object list is not
in the repository: it is megabytes, it grows with every act, and a copy beside its own
declaration drifts. `specs/manifest.json` lists each act with its spec, its narration,
its object count and the digest of its expansion. `python3 tools/expand_specs.py --out
build/acts` writes them; `--check` compares each with the recorded digest, and the test
suite runs the same check. If a spec or a narration changes, the digest changes and the
check says so, which is a smaller thing to review than a four-megabyte diff.
