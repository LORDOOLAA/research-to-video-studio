# research-to-video-studio

[![tests](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/tests.yml)
[![secret scan](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/secret-scan.yml/badge.svg)](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/secret-scan.yml)

A pipeline that turns a research paper into an educational video, with every artifact
on disk, every number traceable to a source, and every visual engine behind one
adapter contract. Python standard library plus ffmpeg; no model, no API key, no paid
service.

![The learning act's resolve: the traced edge has come down onto the cells it grew from, and the two share an edge](docs/media/learning-act-resolve.png)

## Start with the act, not the architecture

Most "programmatic video" projects produce slide decks with nicer fonts: one page per
scene, captured, cut to the next. This one starts from a different unit, and the
reference act exists to show the difference. It is 19.8 s, 1920x1080, 30 fps, with
narration, and you can rebuild it from the repository:

```
examples/learning-world/     the act, its script, and its measured word times
```

Four decisions separate it from a deck, and each one is enforced rather than advised:

**Objects persist; a scene is a time, not a picture.** The 122 cells and 14 frontier
dots exist from `born` until `dies`. What changes at a scene boundary is a property of
an object, not a replacement of the frame.

**A transition is a transformation.** The resolve does not swap a table for a curve.
It thickens the trace and grows the dots, because the curve was always the top edge of
the table. Nothing appears and nothing is discarded.

**A resolve keeps its ground.** When one object resolves into another, the thing it
came from stays on screen as the ground. The curve comes down onto the cells it grew
from and shares an edge with them, because a resolve is a claim about a relationship
and two layers with a gap make the opposite claim. ([ADR 0006](docs/adr/README.md))

**A cue lands on a word, measured from the audio.** The act's length is `LEAD +
measured read + dwell`, quantised to frames - the narration decides how long the act
is, not the other way round. Word times come from silence detection on the take, and
cue-driven motion starts half a fade early, because an object fading in over 0.6 s is
*seen* to arrive 0.3 s after its born time. Measured on the rendered frames: +0.17 s
and +0.00 s from their words.

The rules, and which of them are actually checked on rendered pixels rather than on
JSON, are listed in [`docs/RULES.md`](docs/RULES.md). That table is deliberately
unflattering: four of the visual rules are still only checked on data.

## The pipeline

```
discover → evaluate → place → research → verify → story → script → storyboard
        → scenes → narrate → render → assemble → qa → publish-prep
```

Each stage writes one validated JSON artifact. Cognitive stages (reading a paper,
writing a script) produce a prompt packet that an agent or a person fills in;
deterministic stages run locally.

```bash
python3 -m pip install -e .          # or just put src/ on PYTHONPATH
r2v doctor                            # what is installed and what can run
r2v init my-episode --title "My episode"
r2v --project my-episode stage list   # what each stage needs and produces
```

A six-scene episode lives in [`examples/birthday-problem`](examples/birthday-problem):
real typography, a chart, a derivation, and a claims ledger whose numbers are computed
rather than typed. 86.8 s, rendered and reviewed frame by frame. It is the older
demonstration, built on the scene model the act replaces.

## Why it is different

- **Claims, not vibes.** Every number on screen comes from a ledger entry with a
  provenance class (`established`, `authors_claim`, `reproduced`,
  `original_experiment`, `interpretation`, `hypothesis`) and a locator. A claim classed
  `reproduced` must point at a reproduction that actually ran.
- **No engine owns the look.** Engines render; the compositor paints the channel
  ground, typography and safe area. A clip whose background does not match is
  measured and failed, not tolerated.
- **Composition is measured on the settled frame.** Coverage, quadrant reach and
  dominant-object share are read from the rendered clip at the end of each scene,
  with a midpoint condition so a scene cannot stay empty until the last second. When
  a frame fails, the frame is fixed. The thresholds do not move.
- **Refusals are outcomes.** A stale artifact hash, a camera move keyed to a word that
  is not spoken, a screen-space label with the world running under it, a mark drawn in
  the tone of the thing it marks: each one fails the build with the object named.

## What is not verified

- **The narration in the reference act has not been heard by anyone who built it.** It
  is a reference take: 14.72 s of speech, pauses at sentence boundaries, normalised to
  -16 LUFS. Those are measurements, not a judgement that it sounds right. Replace it
  with your own read.
- **The reference act's numbers are synthetic.** A logistic curve, labelled
  `synthetic_data: true`. It proves the model, not a result.
- **Four visual rules are checked on the artifact, not the frame** - see
  [`docs/RULES.md`](docs/RULES.md). One of them, the counter, was violated in a
  rendered frame while every test passed.
- **Publishing is not implemented.** `publish-prep` assembles what an upload needs and
  stops; nothing is uploaded.
- **[`docs/STATUS.md`](docs/STATUS.md) lists exactly what has been executed** and what
  has only been read. Nothing here is labelled production-ready that has not been run.
- **[`docs/CAPABILITIES.md`](docs/CAPABILITIES.md) is the one page to read when a scene
  will not build**: every capability the spec can express, the spelling that works, and
  the refusal that guards it.

## Three approvals

A person approves the claims (before the script is accepted), the script (before
narration, scenes and rendering) and the finished video (before the publishing kit):

    r2v --project my-episode approve claims --by "Your Name"

Changing the content voids the approval. The command needs a terminal. It is a record,
not a lock: anything that can write the project folder can forge one.

## What the number check does, and does not

Every digit and most spelled-out numbers in narration and on-screen text are compared with
the claims the scene cites. The unit decides what counts: a probability of 0.5073 may be
said as 50.73 percent; 253 pairs may only be said as 253. Rounding is accepted for values
that are not whole numbers, at the precision spoken.

It does **not** check that a claim is true, that the paper says it, or any statement with
no number. Small number words ("two of them") are read only next to "times", "percent",
"-fold" or "out of". Numbers a chart plots under `data_claim` are not recomputed. A
reproduction record must name a real code file; nothing here runs it. A person still has
to read the claims.

## Adding a visual engine

One file implementing three methods (`probe`, `plan`, `render`), plus a docs page. See
[`docs/engines/README.md`](docs/engines/README.md) and
[`src/r2v/adapters/mock.py`](src/r2v/adapters/mock.py) for the smallest working
example.

## Repository layout

```
src/r2v/core        configuration, project state, artifacts, media primitives
src/r2v/modules     discovery, evaluation, curriculum, research, story, direction,
                    audio, video, qa, publish
src/r2v/adapters    one adapter per engine, plus the act model and the narration clock
schemas/            the artifact contracts (JSON Schema)
tools/              capture_frames.mjs: the shared headless capture step
skills/             agent-facing instructions (SKILL.md)
channels/example/   a channel configuration, with placeholder identity
examples/           the reference act, and the older six-scene episode
tests/              unit, integration, end-to-end
docs/               architecture, status, rules, engines, ADRs, audit
```

## Licence

MIT. See [`LICENSE`](LICENSE) and [`THIRD_PARTY.md`](THIRD_PARTY.md).

## Using your own voice files

`r2v --project DIR narrate --provider recorded` writes each scene's text to
`DIR/voice/<scene>.txt`. Put the audio next to it as `<scene>.wav` (or mp3, m4a,
flac, ogg) and run the same command again.
