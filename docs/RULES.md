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
| A mark that summarises a body differs from it in tone | `adapters/act.mark_contrast` | **artifact** | contrast computed from the act's colours |
| A resolve keeps its ground: the source stays as the ground and the two share an edge | ADR 0006, act model docstring | **none** | no check yet; the learning act was fixed by hand |
| The camera answers a question: after a push, something entered, something left, or the emptiness is the point | ADR 0006, act model docstring | **none** | a judgement, and it stays one |
| The counter equals what is on screen | act model docstring | **artifact** | and the artifact check is what missed the 30-vs-37 frame |
| The last counter bucket lives to the end | `examples/learning-world/build_act.py` | **artifact** | |
| A cue lands on the word it names | `examples/learning-world/narration.json` | **frame**, by hand | measured for the learning act: +0.17 s and +0.00 s; not a test |
| A cue is set to the perceptual onset, half a fade after `born` | `adapters/act.cue_onset` | **artifact** | the compensation is computed from `FADE_S` |
| A preview is labelled a preview | process | **none** | |

## What this table says to do next

Four rules are visual and are only checked on data: the counter, the resolve, the
tone rule, and the cue. Three of those four have already been caught failing by a
frame in one day, which is the argument for moving them onto the frame surface.

The shape of that work, so it is not a vague intention: a check that takes a frame
directory plus the act, and measures what the rule is about in pixels - the number of
lit cells against the counter's text, the tone contrast of the traced edge against
the cells it rides on, the frame where the top of the lit region starts climbing
against the frame the cue resolves to. The last of those is already written: it is how
the learning act's cue numbers were measured, and it belongs in the suite rather than
in a session.
