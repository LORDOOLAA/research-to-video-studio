# Testing

```bash
python3 -m unittest discover -s tests -t .
```

No installs are needed: the suite runs on Python's standard library, with ffmpeg
for the media tests. A test that needs something absent skips with the reason,
which is visible in the output.

## The four levels

| Level | Where | What it proves |
| --- | --- | --- |
| Unit | `tests/unit` | schemas, config layering, scoring, graph closure, claims rules, story checks, engine selection, QA checks |
| Integration | `tests/integration` | real adapters, real compositing, real narration files, assembly, acoustic sync measurement |
| End to end | `tests/e2e` | the whole chain through the CLI, including the QA verdict and the publishing kit |
| Real world | `examples/birthday-problem` | the same pipeline on a real six-scene episode with typography and a chart |

## What "pass" means

`r2v qa` fails on any failed check. Skips are reported separately and produce
`pass_with_skips`, so a check that could not run is never mistaken for a check
that passed.

## Deliberately failing fixtures

A check that has never failed is not a check. The suite includes cases that must
fail: an artifact missing a required field, a claim classed `reproduced` with no
reproduction behind it, a non-commercial engine without the channel's opt-in, a
scene that is a static slide, a required label that was never drawn.
