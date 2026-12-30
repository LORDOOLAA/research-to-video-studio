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
| Pixel and sample checks (black frames, frozen clips, cuts, clipping, integrity, chapters, motion quality) | `tests/unit/test_media_checks.py`, 21 tests |
| The full demo episode | six scenes rendered, assembled to an 86.8 s master, reviewed at four-second intervals and per-scene key frames, `verdict: pass_with_skips` (both skips are audio: the demo's narration is silent by design) |

## Written but not verified here

| Area | Why | What would verify it |
| --- | --- | --- |
| Manim adapter | Manim is not installed in this environment | `r2v doctor` on a machine with manim + LaTeX, then a one-scene render |
| SeeCode adapter | The engine is a separate checkout; the CLI itself was verified end to end during the audit (v0.6.7: doctor, render, PNG export) | set `R2V_SEECODE_ROOT` and render one diagram scene |
| Anima / Anatomy / Factory / Teardown adapters | none installed | set the engine root and build one page |
| OpenAI-compatible model provider | requires an endpoint and a key; no paid service is used by default | point it at any local OpenAI-compatible server |
| Publishing upload | deliberately not implemented in 0.1.0 | — |

## What is not verified yet, and why

These are gaps in coverage rather than known defects. The earlier structural-sync
defect is fixed: the no-pad path copies instead of re-encoding, the timeline points
at the padded clip that is actually in the master, and each slot is derived from
that clip's measured duration snapped to the frame grid. It now reports 0.6 ms on
the demo and 0.0 ms in the synthetic fixture.

1. **No live-engine CI.** The five third-party engines are absent from the test
   environment, so their adapters are covered by contract tests only.
2. **Narration is silent by default.** The `silent` provider makes the pipeline
   runnable anywhere; a channel that wants audio configures `command` or `http`.
   The acoustic sync check is therefore skipped on the demo, and is proven
   separately by the toned-track integration test.
3. **The publishing kit is not uploaded anywhere**, by design.
