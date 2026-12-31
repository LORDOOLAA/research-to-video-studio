# What the spec can express

One line per capability: the spelling that works, and the refusal that guards it. This is
the page to read when a scene will not build. It is not a tutorial; `docs/SPEC.md` argues
what the language is for and `specs/README.md` walks through writing one.

Every row is checked by the code named in the third column, and the message in the fourth
is the message you will see, shortened. If a scene will not build and the error is not
here, the language is missing the thing and the answer is to add it, not to write the
scene in Python.

## The declaration

| What it expresses | The spelling | What refuses it |
| --- | --- | --- |
| A spec | `spec_version: 2`, `id`, `data`, `provenance`, `timing`, `camera`, `objects` | `expand` refuses a version that is not 2 |
| The scene's data | `"data": {"heights": [3, 5, 4]}` with `"provenance": {"heights": {"class": "measured", "locator": "…"}}` | `check_data_provenance`: a datum with no provenance refuses; `check_data_is_used`: "data 'heights' is declared and never read by the scene" |
| A figure on screen | a number, or `{"value": 0.48, "claim": "heldout"}` with a row in `claims` | `check_literals`: "the literal 0.48 is not derived from data and names no ledger row"; `check_claims`: a claim that is not declared |
| Geometry the designer chose | `x`, `y`, `w`, `h`, `r`, `size`, `width`, `opacity`, `zoom`, `at`, `along`, `turn`, `born`, `dies`, `x1`–`y2`, a head's `length` and `angle`, a `format`, a ramp | nothing: these are the picture, not a claim about the subject. A field added to `DESIGN_FIELDS` wrongly turns a figure into a free literal, so the list is short on purpose |

## Objects

| What it expresses | The spelling | What refuses it |
| --- | --- | --- |
| A shape | `"kind": "circle" \| "rect" \| "line" \| "text" \| "polyline"` | `check_fields`: "a circle does not have head. It has: …" |
| When it is on screen | `born`, `dies`; a fade is `FADE_S` | nothing today: an object born after it dies renders as absent and only the frame QA would notice, which is a gap worth closing |
| A change over time | `keys: {"x": [[0, 100], [2.5, 600]]}`, or `from_x`/`to_x` with `from_at`/`to_at` | `check_fields`: a keyed property the kind does not have |
| A track's value | a binding with no marker: `[[0, "rate[0]"], [2, "rate[1]"]]` | `_track_value`: "a track value is a binding already, so '=rate[0]' would be drawn as the string" |
| One keyframe | `[[0, "42"]]` holds its value | nothing: a single key is a constant, not an error |
| Text on screen | `"text": "the loss curve"` is a word; `"=loss[0]"` is the value; `"='loss'"` is the word when a datum has that name | `_text_value`: "…is the name of a datum, so a label and a value cannot be told apart" |
| A number written to a decimal | `"format": {"scale": 100, "decimals": 1, "suffix": "%"}` | `check_formats`: an unknown key, a decimal count that is not 0–6, a scale that is not a number |
| Screen space | `"space": "screen"`, with a backing plate by default | the camera never touches screen space; a plate is sized from the text |
| A line as an arrow | `"head": {"length": 18, "angle": 0.5}` | `check_heads`: a head with no length, an angle past a right angle, a head under a projecting camera |
| An object that persists as a shape | `deform: "wrap"` and a `deformations` entry | `check_wrap_geometry`: span, radius and the collection's width must agree |

## Collections and bindings

| What it expresses | The spelling | What refuses it |
| --- | --- | --- |
| One object per row of data | `"in": "cells"` with `"collections": {"cells": {"over": "heights", "as": "c"}}` | `_collection`: a collection with neither `repeat` nor `over` |
| A fixed count | `{"repeat": {"count": "cols"}}` | the same |
| The member's index and value | `c`, `c_value`, `c_index` | `evaluate`: "names 'cx', which is not defined" |
| A two-number row split into two names | `"as_pair": ["px", "py"]` | `_collection`: "every member has to be a pair of two numbers. Member 7 is …" |
| A subset | `"where": "c_value > 0"`, and `where_member` (`where_row` is an alias) inside `rows` | `_collection`: both filters declared at once |
| A grid | `"rows": "cols"` inside a collection | the same |
| An id or a source that follows the member | `"id": "cell_{c}"`, `"source": "cell {c}"` | `_interpolate` + the id check: "cell_{c}: the id still has a placeholder in it" |
| Arithmetic and functions | `"y": "400 - c_value * 40"`; `round`, `min`, `max`, `abs`, `len`, `int`, `float`, `str`, `cue`, `word` | `evaluate`: "calls 'sin', which is not allowed" |
| A named list derived from data | `"derived": {"total": {"kind": "running_total", "over": "heights", "value": "i_value"}}`; kinds `each`, `running_total`, `count`, `plateau` | `_derived`: "unknown kind 'cumsum'" |

## Relationships between objects

| What it expresses | The spelling | What refuses it |
| --- | --- | --- |
| A property that is another object's value | `{"anchor": "node_k", "field": "x"}` | `check_anchors`: a missing target, a field the target lacks, anchors that point at each other |
| A point on a series | `{"sample": "curve", "at": 0.5, "field": "x"}`, `field` x/y/slope, `along` and `turn` to step out | `check_samples`: a missing series, a place outside 0–1, a keyed series; `check_measures`: "along: 'tangent_len' is not a number. along is geometry … rather than a binding" |
| The first place a series passes a threshold | `{"crossing": "curve_line", "threshold": "thresholds[0]", "direction": "above", "field": "x"}`; `field` x/y/index | `_resolve_crossings`: "never passes 40.0 going above. The furthest it reached was 200.0. A mark at the end of the curve would say it crossed when it did not" |
| One object grown out of a collection | `"resolves": "cells"` | `check_resolves` (build and act): a name that is not a collection; a member gone before the resolver arrives; a point more than 2.0 from the nearest member |
| A colour as a scale | `"ramps": {"weight": ["#101318", "#E8A33D"]}` and `"fill": {"ramp": "weight", "of": "k_value", "domain": [0, 1]}` | `check_ramps` and `_ramp_fill`: an undeclared ramp, an empty or inverted domain, a bad direction or outside rule, a datum outside the domain |

## Time, camera and cues

| What it expresses | The spelling | What refuses it |
| --- | --- | --- |
| The length of the scene | `timing: {lead_s, fps, dwell_s}` from the measured read | `check_narration`: a cue word the narration does not say |
| A change on a spoken word | `"born": "cue('a03', 'loss')"` | the same |
| Perceptual onset | `cue_onset(word)` = word − fade/2 | computed, never typed |
| A camera move | `camera: [{t, x, y, zoom, azimuth, elevation, distance, perspective}]`, eased | `check_camera`: a field outside the list; `zoom` must equal `perspective / distance`; a camera inside an object that cuts it refuses with the nearest distance that works |
| A camera that looks into the work | `aim_z` is computed from the objects' depth centre, never typed | `check_camera` |
| A marker that follows a series | `follows` / `run` | `check_followers`: the follower's keys must match the series' points |
| A live count | `live_count_of: "cells"` | the count is measured against the frame by `qa/act_frames.cells_in_frame` |

## What the renderer refuses that the spec cannot see

| What it expresses | The spelling | What refuses it |
| --- | --- | --- |
| An object whose position resolved to nothing | nothing: this is the failure mode | the page counts it, `tools/capture_frames.mjs` reports `unresolved_ids`, and `capture_page` fails the run naming the objects |
| A figure that is not a number | nothing: this is the failure mode | a static text that is not finite refuses the build; a keyed or resolved one fails the capture |
| A dot that would be the size of the frame | nothing: this is the failure mode | the radius is clamped to a twelfth of the frame and counted as `clamped` |
| A point at or behind the camera plane | nothing: this is the failure mode | it has no image and is counted as `clipped` |
| A colour outside a ramp's domain | `"outside": "clamp"` | it is painted with the end colour and reported as `ramp_clamped` with the ids |

## The checks, by name

`expand` runs, in order: `check_data_provenance`, `check_claims`, `check_ramps`,
`check_formats`, `check_literals`, `check_data_is_used`, `check_narration`; then the
expansion itself, then `check_wrap_geometry`, `check_anchors`, `check_resolves`,
`check_samples`, `check_camera`, `check_followers`, `_resolve_crossings` and
`check_measures`.

`build_act_page` runs, in order: `check_provenance`, `check_fields`, `check_measures`,
`check_resolves`, `check_heads`, and the cue check, then writes the page.

`capture_page` fails on `unresolved_ids` and reports `clipped`, `clamped` and
`ramp_clamped`.
