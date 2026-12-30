# Status: what has actually been run

Last updated 2026-12-30, at version 0.1.0.

## Verified by running, in this repository

| Area | Evidence |
| --- | --- |
| Core (config, artifacts, schema validation) | `tests/unit/test_core.py`, 18 tests |
| Discovery, evaluation, curriculum, claims, story, selector | `tests/unit/test_modules.py`, 20 tests |
| Mock engine, compositing, narration, assembly, acoustic sync | `tests/integration/test_pipeline_media.py`, 7 tests |
| SVG engine: seekable page, capture with alpha, ProRes 4444 | same file; also rendered the demo's first scene by hand |
| End-to-end through the CLI | `tests/e2e/test_end_to_end.py` |

## Written but not verified here

| Area | Why | What would verify it |
| --- | --- | --- |
| Manim adapter | Manim is not installed in this environment | `r2v doctor` on a machine with manim + LaTeX, then a one-scene render |
| SeeCode adapter | The engine is a separate checkout; the CLI itself was verified end to end during the audit (v0.6.7: doctor, render, PNG export) | set `R2V_SEECODE_ROOT` and render one diagram scene |
| Anima / Anatomy / Factory / Teardown adapters | none installed | set the engine root and build one page |
| OpenAI-compatible model provider | requires an endpoint and a key; no paid service is used by default | point it at any local OpenAI-compatible server |
| Publishing upload | deliberately not implemented in 0.1.0 | — |

## Known open issues

1. **Structural sync tolerance in the end-to-end fixture.** At 10 fps the synthetic
   fixture reports a 200 ms worst clip-boundary error, which is two frames. The
   cause is frame-quantised padding in `pad_video_to` when the mock clip's encoded
   duration already exceeds its slot. The acoustic measurement agrees the audio is
   where it should be (0 ms), so this is a planning/measurement mismatch, not
   drift. It fails loudly rather than being tolerated; the fix is to derive the
   timeline slot from the padded clip's measured duration.
2. **No live-engine CI.** The five third-party engines are absent from the test
   environment, so their adapters are covered by contract tests only.
3. **Narration is silent by default.** The `silent` provider makes the pipeline
   runnable anywhere; a channel that wants audio configures `command` or `http`.
