# Architecture

Version 0.1 design. This document is the reference the code is written against; where the code and
this document disagree, the code is wrong or this document is stale, and the difference is a bug.

## 1. What this system is

A research-to-video studio: it takes a research area or a specific paper and drives it through
discovery, evaluation, curriculum placement, deep research, claim verification, narrative design,
scripting, storyboarding, scene direction, rendering, narration, assembly, quality assurance and
publishing preparation, keeping every artifact on disk, typed and traceable.

It is a *framework*, not an application. The orchestration, the artifact contracts, the adapter
interfaces and the quality checks are the product. The engines, voices, models and publishing
targets are swappable parts.

## 2. Design principles

1. **Artifacts, not conversations.** Every stage writes a validated file. State is inspectable,
   diffable and resumable; a run can be re-entered at any stage.
2. **The core knows no engine, no voice, no model and no channel.** All four arrive through
   interfaces. A grep of the core for a vendor name should return nothing but documentation.
3. **Cognitive work is delegated, not embedded.** The system does not ship an LLM. Stages that need
   judgement are expressed as *artifact contracts* with a prompt packet; an agent (or a configured
   model endpoint) fills them in. This is what makes it agent-agnostic and free to run.
4. **Absent capabilities degrade loudly.** A missing engine, voice or model produces a skip with a
   stated reason and a non-success status. Nothing silently succeeds.
5. **Determinism where it is possible.** Everything except the cognitive stages is deterministic
   given the same artifacts: the same scene spec renders the same frames, the same timeline
   assembles the same video.
6. **Zero required third-party dependencies.** Python standard library, plus ffmpeg for anything
   that touches media. Everything else is optional and declared.

## 3. Layers

```
        ┌──────────────────────────────────────────────────────────┐
  L4    │  skills/         agent-facing instructions (SKILL.md)    │  prose + references
        ├──────────────────────────────────────────────────────────┤
  L3    │  cli + stages    pipeline, prompt packets, validation    │  r2v/
        ├──────────────────────────────────────────────────────────┤
  L2    │  modules         discovery · evaluation · curriculum ·   │  pure logic,
        │                  research · story · direction · audio ·   │  no I/O surprises
        │                  video · qa · publish                    │
        ├──────────────────────────────────────────────────────────┤
  L1    │  adapters        engine adapters · tts providers ·       │  subprocess and
        │  providers       model providers · publish targets       │  HTTP boundaries
        ├──────────────────────────────────────────────────────────┤
  L0    │  core            config · project state · schemas ·      │  no domain knowledge
        │                  artifact store · logging · errors       │
        └──────────────────────────────────────────────────────────┘
```

Dependencies point downwards only. A module may use `core`; an adapter may use `core`; nothing in
`core` may import a module, adapter or provider.

## 4. Modules

Every module is a directory with a public `__init__.py` exposing its API and its dataclasses.
Status is one of **implemented**, **partial**, or **planned** — the same vocabulary the README uses.

| # | Module | Responsibility | Key artifacts | Status |
| --- | --- | --- | --- | --- |
| 1 | `modules/discovery` | Query arXiv, OpenAlex, Crossref (and Semantic Scholar when configured), normalise records, dedupe, record provenance | `candidates.json` | implemented |
| 2 | `modules/evaluation` | Score candidates against a transparent rubric, produce ranked list with per-criterion reasons | `evaluation.json` | implemented |
| 3 | `modules/curriculum` | Concept graph, prerequisite closure, difficulty, coverage, episode sequencing, cross-episode references | `curriculum.json`, `placement.json` | implemented |
| 4 | `modules/research` | Paper analysis intake, claims ledger with provenance classes, uncertainty, source-to-scene traceability | `analysis.json`, `claims.json` | implemented |
| 5 | `modules/story` | Narrative structure, beats, script, storyboard; retention and pacing checks | `narrative.json`, `script.json`, `storyboard.json` | implemented |
| 6 | `modules/direction` | Scene specification, engine selection, visual constraint checks | `scenes.json` | implemented |
| 7 | `adapters/*` | One adapter per visual engine behind a single contract | `render/<scene>.mp4`, `render/<scene>.json` | implemented (5 engines, 1 mock) |
| 8 | `modules/audio` | Narration segmentation, TTS providers, measured timing, loudness | `narration.json`, `audio/*.wav` | implemented |
| 9 | `modules/video` | Compositing, timeline assembly, subtitles, frame inspection | `timeline.json`, `master.mp4`, `subtitles.srt` | implemented |
| 10 | `modules/qa` | Claim coverage, sync measurement, readability, frame integrity, consistency | `qa-report.json` | implemented |
| 11 | `modules/publish` | Title/description/chapters/tags/thumbnail, metadata validation, upload target (dry-run default) | `publish.json` | implemented (dry-run), planned (live upload) |

"Implemented" means the module's logic exists and its tests run. It does not mean an external
service was exercised: see the maturity table in the README, which states per engine and provider
what has actually been run.

## 5. Pipeline and stages

```
discover → evaluate → place → research → verify → story → script → storyboard
        → scenes → render → narrate → sound → assemble → qa → publish-prep → publish
```

Each stage has three verbs:

- `r2v stage prepare <stage>` writes `.r2v/prompts/<stage>.md` and `.r2v/prompts/<stage>.json`:
  the instructions, the input artifacts, the target schema and the constraints. This is what an
  agent reads.
- `r2v stage submit <stage> <file>` validates the returned artifact against the stage's schema and
  its cross-artifact invariants, then stores it. Invalid input is rejected with the exact path and
  rule that failed.
- `r2v stage run <stage>` executes the deterministic part of the stage (fetching papers, scoring,
  graph closure, rendering, assembly, checks). Some stages have no deterministic part and say so.

Stages that are purely cognitive (`story`, `script`, `storyboard`) have no `run`. Stages that are
purely deterministic (`render`, `assemble`) have no `prepare`/`submit`. The CLI reports which verbs
a stage supports rather than pretending all three exist.

### 5.1 Model providers

`providers/model` defines `ModelProvider.complete(prompt, schema) -> dict`. Two implementations:

- `ManualProvider` (default): writes the prompt packet and waits for a submitted artifact. Requires
  no key, no network, no account. This is the path the project is developed and tested on.
- `OpenAICompatibleProvider`: any endpoint that speaks `/chat/completions`, configured by
  `R2V_MODEL_BASE_URL` and `R2V_MODEL_API_KEY`. Not required, not bundled, not tested against a
  live endpoint in this repository.

## 6. The scene specification

`schemas/scene.schema.json` (version `scene/1`) is the contract between direction and every engine.
It carries what the renderer needs and nothing about how any one engine works:

| Field | Purpose |
| --- | --- |
| `id`, `index`, `act`, `beat_ids` | Identity and position in the episode |
| `intent` | What the viewer must understand after this scene, in one sentence |
| `visual.kind` | Semantic class: `math_derivation`, `algorithm_flow`, `molecular_mechanism`, `mechanical_system`, `manufacturing_line`, `statistical_chart`, `neural_architecture`, `diagram`, `text_card`, `footage` |
| `visual.content` | The material itself: expressions, node/edge lists, series, labels, annotations |
| `visual.must_remain_visible` | Labels or values that may never be hidden or truncated |
| `engine` | `auto` or an explicit adapter id |
| `duration` | `target_s`, `min_s`, `max_s`, and the narration beat ids that set it |
| `constraints` | `min_font_px`, `safe_area`, `palette_role`, `allow_transparency` |
| `provenance` | Claim ids this scene asserts, so a frame can be traced back to a source |

Engines do not see the whole episode. They see one scene plus a `ChannelIdentity` (ground, palette,
type scale) and a `RenderContext` (workdir, cache dir, seed, fps, resolution).

## 7. The adapter contract

`adapters/base.py` defines:

```python
class EngineAdapter(Protocol):
    id: str
    capabilities: Capabilities        # kinds, transparency, deterministic_seek, video_out, requirements

    def probe(self) -> ProbeResult: ...      # is it installed and usable here, and why not
    def plan(self, scene: Scene, ident: ChannelIdentity) -> EnginePlan: ...   # can it do this scene, and how
    def render(self, scene: Scene, ctx: RenderContext) -> RenderResult: ...   # artifacts + measured facts
```

`RenderResult` carries the clip path, whether it has alpha, the actual duration, the frame count,
the engine's own log, and a `facts` dict (e.g. label positions) that QA can check against
`must_remain_visible`.

Three rules make this contract honest:

1. `probe()` must distinguish *absent*, *present but unusable* and *usable*, with a reason string.
2. `plan()` may refuse a scene. Refusal is a normal outcome, not an error, and the selector falls
   through to the next adapter.
3. `render()` must never return a clip it did not verify exists and is non-empty.

Adding an engine means one file implementing those three methods plus a documentation page. The
selector, the compositor and the QA checks do not change.

### 7.1 Selection

`modules/direction/selector.py` scores every adapter for a scene:

1. Hard filters: declared `kind` support, resolution and duration limits, required tooling present
   (from `probe()`), channel policy (`deny` list), and licence class (non-commercial engines are
   excluded unless the channel explicitly opts in).
2. Preference score from the channel's `engine_preferences` (a weight per engine), the scene's
   explicit hint, and a penalty for reusing the same engine in the immediately preceding scene
   (so a video does not become one engine's house style).
3. Tie-break by stable adapter id, so selection is reproducible.

The chosen engine, the score, and the reason are written into `scenes.json`; the rejected
candidates and why are kept too.

## 8. Audio and synchronisation

Narration is split into segments with stable ids tied to beats. A provider returns audio plus the
duration it actually produced. The timeline is built from **measured** durations, never estimated
ones. `modules/qa/sync.py` then measures the assembled file: it locates each segment's audio inside
the master track and compares its start against the timeline's expectation, reporting the worst
offset in milliseconds. A scene whose narration starts more than `max_offset_ms` (default 120 ms)
from its planned position fails QA.

Providers: `silent` (default, needs nothing, produces correctly-timed silence — enough to test the
whole pipeline), `command` (any CLI TTS: piper, espeak-ng, say), and `http` (an endpoint you host).
No provider is bundled, none requires an account, and no paid service is referenced by default.

## 9. Compositing and identity

Engines disagree about backgrounds. The compositor owns the ground:

- An adapter that can render transparency says so, and its clip is overlaid on the channel ground.
- An adapter that cannot gets a **background normalisation** step: the frame is measured (corner
  sample, histogram) and, if it does not match the channel ground, it is either keyed, letterboxed
  with an identity frame, or rejected — the choice is recorded in the timeline so the decision is
  visible rather than silent.
- Typography, safe area and palette roles are applied by the compositor, not by engines.

`ChannelIdentity` is configuration, never code: `channels/example/identity.json` ships with
placeholder values. A channel's real identity lives outside the repository.

## 10. Configuration

Layered, last wins: built-in defaults → `channels/<name>/*.json` → environment (`R2V_*`) → CLI flags.
Secrets are only ever read from the environment or a file named by an environment variable; the
repository ships `.env.example` with placeholders and a loader that refuses to read a committed
`.env`.

## 11. State and storage

A project is a directory:

```
project/
  .r2v/
    project.json        # id, channel, created, schema versions
    stages/             # one directory per stage: inputs, prompt packet, artifact
    cache/              # HTTP cache for discovery, render cache per scene hash
    logs/
  artifacts/            # the artifacts themselves, human-readable
  media/                # audio, frames, clips, master
```

Artifacts are JSON with a `schema` field carrying a version. A loader refuses an artifact whose
major version it does not understand, rather than guessing.

## 12. Testing

| Level | What it proves | Where |
| --- | --- | --- |
| 1 Unit | Schemas, scoring maths, graph closure, selection, timeline arithmetic, subtitle timing | `tests/unit` |
| 2 Integration | Adapters against recorded fixtures and the mock engine; HTTP sources against recorded responses; ffmpeg assembly on generated frames | `tests/integration` |
| 3 End-to-end | A complete run from a fixture paper to a rendered, narrated, assembled, QA'd video, with the mock engine and the silent voice | `tests/e2e` |
| 4 Real-world | The studio run against a real production case, with the report kept in `docs/validation` | manual, documented |

The suite is `python -m unittest discover`. It must pass with Python and ffmpeg alone; tests that
need an engine skip with a stated reason.

## 13. Decisions

Recorded as short ADRs in `docs/adr/`. The ones that shape everything else:

- ADR-0001 Python standard library core, subprocess adapters.
- ADR-0002 Artifact contracts with agent-filled stages instead of a bundled model.
- ADR-0003 Engines stay external; no vendoring.
- ADR-0004 The compositor owns identity, not the engines.
- ADR-0005 Licence: Apache-2.0.
