# Can a film be specified as data?

The question this answers: the channel needs a film of about fifty-two scenes, and the
studio is building them by hand at roughly one act per afternoon. Is the act model
expressive enough that a scene can be *declared* - the objects, what each is born as,
what it transforms into, which word each change lands on, what it resolves to - and a
builder turns the declaration into an act, with nobody writing scene-specific Python?

Short answer: **yes for most of the film, but not yet, and the gap is not where it
looks.** The model already describes a scene completely; what it cannot do is describe
a *family* of objects without writing them out one at a time. Nearly all of
`build_act.py` is arithmetic - column heights, cell coordinates, stagger times, which
cell belongs to which column - and that arithmetic is the thing a spec has to absorb.
The animation vocabulary is ready; the collection vocabulary is missing.

## What the model already covers

Verified by three acts built in it (the pairs mesh, the learning table, and the earlier
six-scene episode):

| Capability | In the model | Notes |
| --- | --- | --- |
| Objects that persist | `born` / `dies` per object | a scene is a time, not a picture |
| Kinds | rect, circle, line, text | enough for every diagram built so far |
| Space | `space: screen` vs world | the camera never touches screen space |
| Numeric transitions | `from_X` / `to_X` / `from_at` / `to_at` | x, y, r, text, fill, stroke-width |
| Discrete swaps | `fill`, `text` at a time | a colour or a word changes in place |
| Camera | keyframes on x, y, zoom, azimuth, elevation, perspective, distance, eased | can be keyed to a spoken word; a field outside that list refuses, the way an unknown object property does |
| Camera position | `distance` along the view axis, measured from the object's own depth centre | may be smaller than the object, which is how a camera gets inside a tube; `zoom = perspective / distance` is enforced, and a camera outside the object that still cuts it refuses with the nearest distance that works |
| Timing from the voice | lead + measured read + dwell, frame-quantised | the act's length is derived |
| Cues | word -> absolute act time, refuses if the word is absent | measured word times from the audio |
| Perceptual onset | `cue_onset(word)` = word - fade/2 | computed from `FADE_S`, not typed |
| Provenance | per-object `source` + hash | refuses the build on a mismatch |
| Composition gates | coverage band, object floor, quadrants, midpoint | measured on the rendered clip |
| Deformation | a closed set of named deformations, each taking an animated scalar | `wrap` takes axis, centre, radius, span, amount; span, radius and the collection's width must agree or the build refuses |
| Perspective | declared on the camera, checked by the near-to-far ratio | a point at or behind the camera plane has no image and is not drawn |
| Text | `"text": "the loss curve"` is a literal; `"text": "=loss[0]"` is the value; `"text": "='loss'"` is the word | a word never binds because it equals a key, and a label that is exactly a datum's name refuses |
| Crossing | `"x": {"crossing": "curve_line", "threshold": "thresholds[0]", "direction": "above", "field": "x"}` | the first place the series passes the threshold; `field` is x, y or index, so a mark sits on the crossing and a label can read the step count |
| Ramps | `"ramps": {"weight": ["#101318", "#E8A33D"]}` and `"fill": {"ramp": "weight", "of": "k_value", "domain": [0.0, 1.0]}` | the datum is coloured through the scale; `direction` is ascending or descending, and `outside` is refuse (the default) or clamp, which the render reports |
| Track text | `"keys": {"text": [[0, "rate[0]"], [2, "rate[1]"]]}` | a track value is a binding by definition; an `=` on a track refuses |
| Format | `"format": {"scale": 100, "decimals": 1, "suffix": "%"}` on a text object | 0.9964 is written 99.6%; without a format the number is the number |
| Resolves | `"resolves": "cells"` on the object that grows out of a collection | the build turns it into the members' ids; a name that is not a collection refuses, and so does a resolve whose points do not touch its members or whose source is gone before it arrives |
| Pairs | `"as_pair": ["px", "py"]` on a collection whose members are two-number rows | each member gives two scalars, so a scatter reads `px` and `py`; a member that is not a pair, a pair that is not two numbers, or a name list that is not two names refuses |
| Anchors | a property that resolves to another object's value: `{"anchor": "node_k", "field": "x"}` | resolved every frame, so an edge follows a node that moves; a missing target, a field the target lacks, or a circle of anchors refuses at build time |
| Heads | a line with `{"head": {"length": 18, "angle": 0.5}}` draws an arrow: the head is two strokes at the tip, part of the same object | follows the shaft wherever its end goes, keyed, anchored or sampled; a head with no length, an angle past a right angle, or a head in a projecting act refuses |
| Samples | a value at a point on a series: `{"sample": "curve", "at": 0.5, "field": "x"}`, with `along` and `turn` to step out along the tangent | `field` is x, y or slope; a missing series, a series with no points, a place outside it, or a series whose points move refuses at build time |

That is a complete scene language. A scene written as data in this vocabulary would
render exactly as it does now.

## What a declarative spec still needs

Ordered by how much work they remove, not by how hard they are.

1. **Collections.** There is no way to say "one rect per row of column 5". The 122
   cells are 122 explicit objects; the fourteen frontier dots are fourteen explicit
   objects. Without repetition over data, a spec is a longer way to write the same
   Python. This is the single largest gap and it is the one that decides the answer.

2. **Bindings, not coordinates.** Almost every number in an act is derived from
   another object: a cell's y from its row, a frontier dot from the top of its column,
   a segment from the previous dot, a label from the thing it names. The model has no
   expression for "this is that, plus an offset", so all of it is arithmetic in the
   builder. The act model's docstring already claims "text is anchored: a label names
   an object and inherits its position" - that claim is aspirational today; text is
   positioned absolutely. A spec needs anchors and offsets as first-class, which also
   makes the claim true.

3. **A data source with provenance.** The act carries no data artifact. `accuracy()`
   is synthesised inside the builder, which is fine for a reference act and useless
   for an episode whose whole point is that every number traces to a claim. A spec
   needs to name its data and carry the ledger binding, so a value on screen is
   traceable to an entry rather than to a function call.

4. **Derived collections.** "The top of each column", "the set of cells lit at time
   t", "the running total" are computed structures, not literals. A spec needs a small
   closed set of derived forms - boundary of a collection, count of a collection live
   at t, prefix sum - rather than an expression language. A closed set is testable;
   an expression language is a programming language with worse tooling.

5. **Stagger and schedule.** Births are spread across a window by hand: `born_of(col)`
   is a linear interpolation with a plateau exception. A spec needs `stagger` over a
   collection with an easing and a window, and one exception mechanism for "this group
   waits for that word". The plateau/climb split in the learning act is exactly a
   schedule keyed to two cues, and it should be declarable as two groups.

6. **Layout.** The grid geometry (cell 70, gap 12, origin 300/1240) is numbers in a
   builder. A spec wants a grid with a safe area, so a scene reflows when the frame
   changes instead of being re-typed at 1080p.

7. **A small set of dynamic behaviours.** A counter that equals what is on screen is
   not a static value; it is a rule that reads the timeline. Three or four named
   behaviours (live count of a collection, value of a bound datum, text from a format)
   cover every case I have hit. Arbitrary callbacks would break portability, which is
   the constraint below.

## What genuinely needs hand-written logic

Not many scenes, but not zero, and the number is worth being honest about.

- **A new visual device.** The first scene that needs a device the vocabulary lacks -
  an arrow field, a matrix, a morph between two shapes, a particle system - has to be
  written. After that it is a component and later scenes declare it.
- **An animation whose timing curve is the argument.** If the point of a scene is that
  something accelerates, decelerates or stalls at a specific instant, expressing it as
  a schedule plus a cue is worse than writing the curve, and should be allowed as an
  escape hatch that is visibly marked as such.
- **Anything where the geometry comes from a simulation** rather than from data - a
  gradient descent path, a physical system. The result is data once it has run, so the
  honest shape is: run it, save the trajectory as an artifact, declare the scene over
  that artifact.

## The estimate

Split by device rather than by scene, because that is how the work actually
decomposes. A fifty-two scene explainer of this kind reuses on the order of ten to
fifteen visual devices (grid, curve, bars, vector field, matrix, highlight sweep,
counter, label stack, dot cloud, annotation arrow). With a spec that has collections,
bindings, a closed set of derived forms, schedules, and a component library of those
devices:

- **Roughly 40 to 45 of the 52 scenes are pure data** - a declaration of components
  over data, a camera, and a narration script with cues.
- **Roughly 7 to 12 need something hand-written**, and most of those are the scenes
  that introduce a device, which then become components for the rest.

The cost moves rather than disappearing: about 3 to 5 days to build the spec, the
derived forms and the first ten components, against roughly 40 hours to hand-build 52
scenes now - and the hand-built version is 40 hours again for the next film, while the
spec version is data entry after the first.

**The recommendation:** build the spec, and build it by porting the learning act into
it first. If the learning act cannot be expressed as data, the spec is wrong; it is the
hardest small case (collections, bindings, a cue-driven schedule, a resolve, a live
counter) and it is already rendered, so the port has a frame-by-frame reference.

## The constraint: the studio's kit is separate and diverging

A spec is only worth building if it survives either implementation, so these are
properties of the format rather than of my code:

1. **It is a data contract, not an API.** Versioned JSON with a schema, consumable by
   either kit. No callbacks, no per-scene code, no import of a Python module. A format
   that requires the consumer to run code is a plugin system for one codebase.
2. **The vocabulary is shared and semantic, not syntactic.** Both kits must agree on
   what a `rect` is, what `born` means, that `space: screen` never enters the camera
   transform, and that a transition is a property change on an existing object. Naming
   can differ per implementation; semantics cannot. The risk is not that the two kits
   disagree about syntax, it is that they disagree about what a transition *is*.
3. **Timing is derived, not declared.** The spec carries the narration artifact and a
   policy (lead, dwell, frame quantisation, fade), and each implementation derives the
   clock from it. If a spec contains absolute times, the two kits will drift the first
   time a read is re-recorded.
4. **The cheap rejections run on the spec, before pixels.** Provenance, cue resolution,
   the space rule and the tone rule are all checkable on the declaration. A scene
   should be rejectable in milliseconds, and a render should only happen for a
   declaration that already passed. The frame checks then run on the output.
5. **The acceptance test is a port, not an opinion.** The format is proven when the
   learning act is generated from the spec by both kits and the rendered frames agree
   within a stated tolerance - coverage, object share, and the frame where each cue
   resolves. Until that exists, "portable" is a claim like any other.

## What I would not do

- Do not build an expression language. A closed set of derived forms is testable; a
  mini-language is a compiler with no users.
- Do not let the spec describe what a component *looks like*. A component is a device
  with its own internal geometry and reveal; the spec says which one, over which data,
  with which cues. Otherwise every scene becomes a layout exercise again.
- Do not port fifty-two scenes before the learning act ports cleanly.
