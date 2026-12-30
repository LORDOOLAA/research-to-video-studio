# research-to-video-studio

[![tests](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/tests.yml)
[![secret scan](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/secret-scan.yml/badge.svg)](https://github.com/LORDOOLAA/research-to-video-studio/actions/workflows/secret-scan.yml)

A modular pipeline that turns a research paper into an educational video, with
every artifact on disk, every number traceable to a source, and every visual
engine behind one adapter contract.

**Status: 0.1.0, early.** The core, the artifact contracts, the adapters, the
compositor, the QA checks and the test suite exist and run. Publishing upload is
not implemented. Nothing here is labelled production-ready that has not been run;
[`docs/STATUS.md`](docs/STATUS.md) lists exactly what has been executed and what
has only been read.

## What it does

```
discover → evaluate → place → research → verify → story → script → storyboard
        → scenes → render → narrate → assemble → qa → publish-prep
```

Each stage writes one validated JSON artifact. Cognitive stages (reading a paper,
writing a script) produce a prompt packet that an agent or a person fills in;
deterministic stages run locally. That split is why the framework needs no model,
no API key and no paid service.

## Quick start

```bash
python3 -m pip install -e .          # or just put src/ on PYTHONPATH
r2v doctor                            # what is installed and what can run
r2v init my-episode --title "My episode"
r2v --project my-episode discover "graph neural networks" --limit 10
r2v --project my-episode stage list   # what each stage needs and produces
```

A complete demo lives in [`examples/birthday-problem`](examples/birthday-problem):
six scenes, real typography, a chart, a derivation, and a claims ledger whose
numbers are computed by a script rather than typed by hand. The full six-scene
cut has been rendered and reviewed: 86.8 s, 1280x720 at 24 fps, with frames sampled
every four seconds across the whole cut and every scene's key frame inspected. It
passed its own quality checks with two skips, both audio, because the demo's
narration is silent by design. See [`docs/STATUS.md`](docs/STATUS.md).

```bash
cd examples/birthday-problem && python3 build_demo.py
./run.sh ../birthday-run          # init → scenes → narrate → render → assemble → qa
```

## Why it is different

- **Claims, not vibes.** Every number on screen comes from a ledger entry with a
  provenance class (`established`, `authors_claim`, `reproduced`,
  `original_experiment`, `interpretation`, `hypothesis`) and a locator. A claim
  classed `reproduced` must point at a reproduction that actually ran.
- **No engine owns the look.** Engines render; the compositor paints the channel
  ground, typography and safe area. A clip whose background does not match is
  measured and failed, not tolerated.
- **One contract for every engine.** `probe`, `plan`, `render`. Absent, unusable
  and usable are three different answers, and a refusal is a normal outcome that
  the selector records.
- **Sync is measured.** The worst offset between planned and actual audio
  placement is computed from the assembled file, not assumed from durations.
- **Zero required dependencies.** Python standard library plus ffmpeg.

## Adding a visual engine

One file implementing three methods, plus a docs page. See
[`docs/engines/README.md`](docs/engines/README.md) and
[`src/r2v/adapters/mock.py`](src/r2v/adapters/mock.py) for the smallest working
example.

## Repository layout

```
src/r2v/core        configuration, project state, artifacts, media primitives
src/r2v/modules     discovery, evaluation, curriculum, research, story, direction,
                    audio, video, qa, publish
src/r2v/adapters    one adapter per engine, behind one contract
schemas/            the artifact contracts (JSON Schema)
tools/              capture_frames.mjs: the shared headless capture step
skills/             agent-facing instructions (SKILL.md)
channels/example/   a channel configuration, with placeholder identity
examples/           the demo episode
tests/              unit, integration, end-to-end
docs/               architecture, status, engines, ADRs, audit
```

## Licence

MIT. See [`LICENSE`](LICENSE) and [`THIRD_PARTY.md`](THIRD_PARTY.md).
