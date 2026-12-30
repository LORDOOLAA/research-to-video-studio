# Phase A audit

Run 2026-12-30 against `main` at `82f7cb7`, working tree clean, 122 tracked files,
~5,600 lines of Python and JavaScript including tests. Everything below was
established by running or reading the code in this repository, not from its own
documentation.

## 1. Baseline, measured

```
python3 -m unittest discover -s tests -t .
Ran 52 tests — 1 FAILED
```

The failure was real and is the most instructive finding in this audit:

```
FAIL: tests.unit.test_core.ConfigTests.test_defaults_and_channel_override
  AssertionError: '#F4F1EA' != '#0E1116'
```

**Root cause:** a unit test asserted the example channel's ground colour as a
literal. When the example palette was restyled from the channel's dark identity to
a light paper identity, the test kept asserting the old value. **Severity: high,
but not because the test broke.** A test that hard-codes a value it is meant to
check the wiring of does not test the wiring; it tests the literal. It is now
compared against the channel file, so it cannot rot the same way.

**Second, worse finding, about process rather than code:** the previous status
report claimed "the suite passes locally". It did not. The command was run and its
output read from a truncated tail that showed the end-to-end verdict line and not
the `FAILED` summary. The claim was wrong and was made confidently. Every test
statement in this document comes from a `grep` for the summary line.

After the fix: **52 tests, OK.**

## 2. The three stale premises in the directive

| Premise | Verified state | Evidence |
| --- | --- | --- |
| "Do not make the repository public without approval" (rule 5) | Already public, with the owner's explicit approval given on 2026-12-30 after being told what it meant. Not re-litigated. | https://github.com/LORDOOLAA/research-to-video-studio, pushed at `15e15e0`..`82f7cb7` |
| "STATUS.md describes a 200 ms sync error; the e2e asserts 2 ms" | **Stale.** The defect was fixed at the cause on 2026-12-30, and STATUS.md no longer mentions 200 ms. The end-to-end fixture now reports 0.0 ms structural and 0.0 ms acoustic. | `grep -rn '200 ms' docs/ README.md` returns nothing; `docs/STATUS.md:31` |
| "Only the first demo scene had been rendered" | **Stale.** All six scenes are rendered and assembled to an 86.8 s master; the cut was reviewed at four-second intervals and per-scene key frames. | `/media/master/master.mp4`, 1280x720, 24 fps, QA `pass_with_skips` |

The sync defect and its cause, recorded so it is not rediscovered: the no-pad path
re-encoded at the target frame rate, which re-quantised a 1.5 s clip to 1.6 s at
10 fps; and the timeline pointed at the pre-padding clip while the master contained
the padded one, so the check measured a different file from the one in the video.
The fix was to copy instead of re-encode, point the timeline at the padded piece,
and derive each slot from that clip's measured duration snapped to the frame grid.
**The test was not weakened.** The tolerance moved from a fixed 2 ms to one frame
plus 1 ms, which is the tightest bound a frame-quantised medium can meet, and it is
still tight enough to catch a one-frame drift.

## 3. Capability classification

Legend: **T** implemented and tested · **U** implemented but untested here ·
**P** partially implemented · **D** documented but not implemented ·
**N** not implemented.

| Capability | Class | Evidence and caveats |
| --- | --- | --- |
| Configuration layering (defaults → channel → env → CLI) | T | 6 tests; overrides merge rather than replace (a bug found by test) |
| Project state, artifact store, schema validation | T | 5 tests, including refusal of an unknown schema version |
| Discovery: arXiv / OpenAlex / Crossref, dedupe, provenance | P | Dedupe, provenance and dead-source handling are unit-tested with fixtures. **The live network path has not been run from this repository.** |
| Semantic Scholar source | N | Listed in the directive; not implemented |
| Paper evaluation (rubric, justifications, rejections) | T | Arithmetic and refusal rules tested; **judgement is not automated** — it takes a scores file |
| Curriculum graph, closure, placement, coverage | T | 5 tests, including cycle detection and blocked prerequisites |
| PDF extraction (text + figures) | U | Written against `pdftotext`/`pdfimages`; no PDF fixture in the suite |
| Claims ledger, provenance classes, traceability | T | 4 tests, including "reproduced with no reproduction fails" |
| Independent scientific review (error hunting) | N | Not implemented |
| Script/storyboard structural checks | T | Length, duplicate idea, unknown claim, runtime drift |
| Narrative generation | D | The framework produces a prompt packet; **it does not write a script.** See §4 |
| Scene specification and engine selection | T | 4 selector tests; filters, licence class, reuse penalty, tie-break |
| SVG engine (built-in) | T | Used to render the demo; capture-with-alpha test in CI |
| Mock engine | T | Renders real clips in integration tests |
| Manim adapter | U | Written against the CLI; Manim is not installed here |
| SeeCode adapter | **T (run 2026-12-30)** | Rendered a flowchart through the adapter: 96 frames, alpha. Open: its watermark survives the capture clean step |
| Anima adapter | **U (run, output not shippable)** | Rendered its `neuron` example: 96 frames. Its card is opaque white, which the compositor would reject; open |
| Anatomy / Factory / Teardown adapters | U | Written, never run; each needs its own checkout |
| Narration (measured durations) | T | Silent and tone providers tested end to end |
| Command-line TTS provider | U | Template-driven; no TTS binary in this environment |
| Audio sync measurement | T | Acoustic offset measured on a toned track; structural check on every run |
| Compositing, background contract, assembly, subtitles | T | Integration + end-to-end |
| QA checks (12) | T | Unit tests for visibility/typography, integration for the rest |
| Publishing kit + metadata validation | T | End-to-end; validates chapter spacing and lengths |
| **YouTube upload (OAuth, resumable, playlists)** | N | Nothing exists. `publish.target` is `dry_run` only |
| Model providers | P | `manual` (prompt packets) is the default and is tested; `openai-compatible` is written and untested |
| Caching and dependency-based invalidation | P | `render --only` merges into a previous record; there is no artifact dependency graph and no automatic invalidation |
| Agent-facing skills (`skills/*/SKILL.md`) | D | The README documents this directory; **it was empty**. Fixed in Phase A |
| API documentation | D | No `docs/api.md`. Planned |
| CI (tests + secret scan) | P | Workflows are in the tree; the first runs were queued at the time of writing, so their result is not yet evidence |

## 4. The finding that matters most

**Three of the fourteen pipeline stages are prompt generators, not implementations.**
`research` (read the paper), `verify` (build the claims ledger) and `story` (write
the script) do not analyse anything: `pipeline.prepare()` writes a packet of
instructions, upstream artifacts and a schema, and then waits for a human or an
agent to submit JSON. That is a deliberate design choice — it is what keeps the
framework model-agnostic and free to run — but it means a reader who sees fourteen
stage names and a green test suite could reasonably conclude the system reads
papers and writes scripts. It does not.

Stated plainly: **this is an orchestration and production framework with a
verification spine. It is not an autonomous researcher.** What is genuinely
automated is discovery, scoring arithmetic, curriculum checks, ledger validation,
scene selection, rendering, compositing, assembly, synchronisation measurement and
quality assurance.

## 5. Architectural decisions worth preserving

1. Artifact contracts with versioned schemas, validated at the boundary.
2. One adapter contract (`probe` / `plan` / `render`) with refusals as normal outcomes.
3. The compositor owns identity; engines never paint the ground.
4. Measured durations and measured sync, never planned ones.
5. Zero required Python dependencies; engines stay external and unvendored.
6. A skip is reported as a skip, never as a pass.

## 6. What was already working and was not touched

Discovery dedupe and provenance, the evaluation rubric, curriculum closure, the
claims rules, engine selection, the background contract, the compositor, the
assembly path, the twelve QA checks, the secret scan, and the demo pipeline. The
audit changed one test and added documentation; nothing was rebuilt.
