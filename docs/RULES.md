# The rules, and what actually checks them

Every rule below is written somewhere in the code or the ADRs, because a rule that
lives only in a conversation is a rule that dies with the conversation. This page is
the honest second half: **what verifies each one**. Three surfaces are possible, and
they are not equal.

- **frame** - a check that reads rendered pixels. It can catch a rule about what the
  picture shows.
- **artifact** - a check that reads the JSON an act is built from. It catches
  inconsistencies in the data, and it cannot catch a rule about what a viewer sees.
- **none** - a judgement, or a rule nobody has mechanised yet.

The distinction is not bookkeeping. A counter read 30 while 37 cells were lit: the
rule was written down, the data was self-consistent, every test passed, and the frame
was the only thing that noticed. A rule about the picture has to be tested on the
picture.

| Rule | Where it is written | Verified by | Notes |
| --- | --- | --- | --- |
| Ink covers 8-25% of the settled frame | `modules/qa/media_checks.composition` | **frame** | mean of the last tenth of the scene, measured on the clip |
| The dominant object is at least 40% of the frame | same | **frame** | the floor is fixed; a frame is fixed to meet it, never the reverse |
| Ink reaches three of four quadrants | same | **frame** | |
| A scene reaches half its settled coverage by its midpoint | same | **frame** | stops "empty until the last second" |
| The clip-wide median is reported, not gated | same | **frame** | printed beside the settled numbers |
| Every object carries the hash of its source | `adapters/act.check_provenance` | **artifact** | refuses the build |
| A camera move keyed to a word resolves, or the build refuses | `adapters/clock.check_cues` | **artifact** | refuses the build |
| Legible things are screen space, and screen-space text gets a backing plate | `adapters/act.screen_overlap` | **artifact** | geometry from the act, not from the frame |
| A mark that summarises a body differs from it in tone | `adapters/act.mark_contrast` | **artifact** and **frame** | `trace_contrast` measures 3.36:1 from the pixels of the final frame |
| A track value is a binding already; an `=` on a track refuses | `spec/build._track_value` | **artifact** | one field with two rules is a trap: the marker on a track would draw the string and format to NaN |
| A figure that is not a finite number never reaches the screen | `adapters/act` text path, page `__unresolved` | **artifact** and **frame** | a static text that is not finite refuses the build; a keyed or resolved one fails the capture and names the object |
| A render is finished when the picture never stops moving for long: the longest still run is gated on the muxed master | `modules/qa/picture.py`, `qa.still_ceiling` | **frame** | the gate warns in qa and fails at publish, unless `qa.picture_override` records a one-line reason; the three worst still runs are printed with their times. The 10 s ceiling is provisional, from one rejected film at 21.93 s and one accepted at 8.30 s. The share of changing frames is the companion floor at 2.5%, also provisional, and never decides the gate alone. A picture that cannot be measured fails the run and says the gate could not look, because a skip reads as coverage and is not. Neither number asks whether anything was worth watching |
| A paced scene draws every sentence it speaks | `modules/story/pacing.py` | **artifact** | a sentence with no visual event refuses and quotes the sentence |
| A crossing is the first place a series passes a threshold, and a series that never does refuses | `spec/build.crossing_of`, `_resolve_crossings` | **artifact** and **frame** | the refusal names the furthest the series reached, because a mark at the end of the curve would say it crossed when it did not |
| A colour is a scale, not a hex per cell: a fill is a datum through a declared ramp | `spec/build.check_ramps`, `ramp_colour` | **artifact** and **frame** | a ramp that is not declared, a domain that is empty or inverted, and a datum outside the domain all refuse; `outside: clamp` paints the end and the render reports how many |
| A declaration expands in time linear in its objects | `spec/build._interpolate` | **artifact** | measured with `tools/measure_expand.py`: a 97 by 97 grid whose data is as long as its object count expands in 0.75 s and took 92 s when every object walked the whole scope; a shipped spec, whose data is short, shows 0.74 s against 1.24 s |
| A word is a word: a text value binds only when it is written `=…` | `spec/build._text_value` | **artifact** | a label that is exactly a datum's name refuses and names both ways out |
| A constant is held: a track with one keyframe reads its value | page `trackAt` | **artifact** | a single key used to be skipped, so the figure was never drawn |
| A figure is written to its format, in the builder and in the page alike | `adapters/act.format_number`, page `r2vFormat` | **artifact** | 0.9964 with scale 100, decimals 1 and a % suffix is 99.6% in both |
| at, along and turn are geometry, not bindings | `adapters/act.check_measures` | **artifact** | refuses a measure that is not a finite number, at expand and at the page |
| Nothing that resolves to nothing renders as a success | page `__unresolved`, `tools/capture_frames.mjs`, `adapters/capture.capture_page` | **artifact** | the capture fails and names the objects whose position is not a number |
| A resolve keeps its ground: the source stays as the ground and the two share an edge | ADR 0006, `adapters/act.check_resolves` | **artifact** | refuses the build: a member gone before the resolver arrives, or any resolver point more than 2.0 from the nearest member's box |
| The camera answers a question: after a push, something entered, something left, or the emptiness is the point | ADR 0006, act model docstring | **none** | a judgement, and it stays one |
| The counter equals what is on screen | act model docstring | **frame** and artifact | `qa/act_frames.cells_in_frame` counts bodies; it found 122 in the final frame against a declared 122 |
| The last counter bucket lives to the end | `examples/learning-world/build_act.py` | **artifact** | |
| A cue lands on the word it names | `examples/learning-world/narration.json` | **frame** | `motion_onset` reports 11.53 s against a word at 11.367 s: +0.17 s |
| A cue is set to the perceptual onset, half a fade after `born` | `adapters/act.cue_onset` | **artifact** | the compensation is computed from `FADE_S` |
| A preview is labelled a preview | process | **none** | |

## What this table says to do next

Three of the four visual rules now have a frame check in `modules/qa/act_frames.py`:
the counter, the tone rule and the cue. The resolve-keeps-its-ground rule is the one
left, and it is the hardest, because it is a relationship between two objects rather
than a property of one.

Running those checks against the real act found two faults in the checks themselves,
both worth recording: a mark crossing a body splits it into fragments, so a body count
must use the median area rather than raw components (128 fragments for 122 cells); and
an empty or fading frame can be mistaken for motion, so the search must start after the
build-up rather than at frame zero.

The shape of that work, so it is not a vague intention: a check that takes a frame
directory plus the act, and measures what the rule is about in pixels - the number of
lit cells against the counter's text, the tone contrast of the traced edge against
the cells it rides on, the frame where the top of the lit region starts climbing
against the frame the cue resolves to. The last of those is already written: it is how
the learning act's cue numbers were measured, and it belongs in the suite rather than
in a session.

## The technique that found two defects today

When the same thing is expressed twice - once as a loop in a builder and once as a
declaration - **the differences between the two are bugs in one or the other.** It found
the counter that stepped every second column, and it found a stagger divided by columns
instead of columns-minus-one, which made the last climbing column arrive 0.6 s early.

The technique only works while both expressions exist, so at least one hand-built act
stays alive permanently as a reference implementation for exactly this reason. Deleting
the hand-written version after the port would delete the technique with it.
