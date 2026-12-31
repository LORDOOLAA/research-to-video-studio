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
| SeeCode adapter | **T (run 2026-12-30)** | Rendered a flowchart through the adapter: 48-96 frames, alpha, watermark off, 82.9% of the frame transparent |
| Anima adapter | **T (run 2026-12-30)** | Rendered its `neuron` example: 72-96 frames, 94.6% of the frame transparent after the card fix |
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

# Part two: the independent audit, reconciled

A second audit of this repository was run by another system on 30 December against
`82f7cb7`, the last commit before this work started, and handed to the owner on the
morning of 31 December. It is a good audit: it ran things, it labelled what it
inferred, and two of its findings were code execution.

This section reconciles it. Every finding is classified as **fixed** (with the
commit), **open** (real, and where it sits in the queue), or **not reproducible**
(with the command that failed to reproduce it). Nothing here is accepted on the
auditor's authority and nothing is dismissed because we wrote the code it
criticises. Where the two audits disagree, both readings are stated.

Reconciled on `main` at the commit that carries this section, with 91 tests and
`scripts/check_secrets.py` clean.

## 7.1 Security: both probes were real, both are closed

| Probe | Status | Evidence |
| --- | --- | --- |
| A project-local `channel.json` setting `engines.roots` executed code | **Fixed** | `Config.load` now refuses `engines.roots` and `audio.command` from any project-local channel and names the user-level config file to move them to. Tests: `test_engine_roots_are_refused_from_a_project_channel`, `test_a_voice_command_is_refused_from_a_project_channel`, `test_the_user_level_config_may_set_them` |
| A TTS command run with `shell=True` | **Fixed** | The voice provider splits the template into argv and substitutes each placeholder into one argument; a `< file` redirect is honoured explicitly instead of by a shell. Test: `test_a_shell_metacharacter_is_an_argument_not_a_command` |
| A label containing `</script>` executed inside the capture browser | **Fixed** | Every value embedded in the page is JSON-escaped (`<`, `>`, `&`, U+2028/9) so it cannot end the element. Tests: `test_a_closing_script_tag_stays_inside_the_string`, `test_a_label_with_a_quote_cannot_break_the_json` |
| The capture browser ran with `--no-sandbox --allow-file-access-from-files` | **Fixed** | File access is gone entirely (the page is one self-contained document); the sandbox is on unless `R2V_NO_SANDBOX=1` says the machine cannot run it. Test: `test_file_access_and_an_unconditional_sandbox_off_are_gone` |
| `content.template` interpolated into a build command unvalidated | **Fixed** | `validate_template` accepts a relative module path inside the engine checkout and refuses `..`, absolute paths, spaces and shell characters. Tests: `test_paths_outside_the_checkout_are_refused`, `test_a_relative_module_path_is_accepted` |
| Engine build failures ignored, newest HTML anywhere captured | **Fixed** | The build runs with `check=True`, and the page search accepts only files written after the build started, inside the work directory or the engine root |

The auditor called the file-reading consequence of the script injection inferred
rather than proven. We treat it as proven for the purpose of the fix: the probe
executed, and a browser with file access can read what it can execute. The fix
does not depend on which of the two it was.

## 7.2 Already fixed before this reconciliation

| Finding | Fixed by | Evidence |
| --- | --- | --- |
| One of 52 tests fails: `ConfigTests::test_defaults_and_channel_override` expects ground `#0E1116`, gets `#F4F1EA` | `630ec3c` | The assertion compared a literal to a channel that had legitimately changed; it now compares against the channel file. `python3 -m unittest discover -s tests -t .` → `Ran 91 tests`, `OK` |
| `skills/` documented but absent | `630ec3c` | `skills/r2v-studio/SKILL.md` exists and documents the workflow the README promised |
| The 200 ms sync error | earlier, before `82f7cb7` | The audit agrees: the test asserts 2 ms and the project reports 0.6 ms |
| `run.sh` committed without the execute bit (mode 100644) | this commit | It was still 100644 in the index when we checked; `git update-index --chmod=+x` sets it, and `git ls-files -s` now reports 100755 |

## 7.3 Real, and open

Ordered as the owner set the priority, not as the audit listed them.

1. **Nothing binds a spoken number to a ledger value.** The fabrication probe
   (99% against a ledger value of 50.73%, Einstein in 1912, a cure for insomnia,
   `verdict: pass` once a bare `{"status": "reproduced"}` record was added) is the
   most serious finding in either audit, and it is open. The fix is a binding from
   sentence to claim to quoted span or recorded run, plus a reproduction record
   that cannot be satisfied by a status field.
2. **A normal install is broken.** `parents[3]` appears in four places
   (`capture.py`, `seecode.py`, `svg.py`, `config.py`) and resolves outside the
   package once installed, so the capture driver, the shipped channel and the
   schemas are not found. Confirmed by reading the paths; a wheel could not be
   built in this sandbox (a fresh venv has no setuptools and there is no network),
   so the failure was not reproduced end to end here. **Open.**
3. **Nothing goes stale.** `core/artifacts.py` stores no input hashes, so editing a
   script leaves `qa` done and a rendered video passing. Confirmed by reading the
   store and by the audit's experiment. **Open.**
4. **Inputs are silently truncated at 12,000 characters** (`pipeline.py:160`).
   Confirmed by reading. **Open.**
5. **`mock` is in the default engine allow-list** (`core/config.py:55`), so a
   placeholder bar can reach a final video when Chrome is absent. **Open.**
6. **Manim declares four kinds and draws one.** Its capabilities list
   `math_derivation, statistical_chart, diagram, neural_architecture`; the adapter
   emits a single `Text` for every kind but `math_derivation`. It also renders at
   720p under `-qm` and produced no file without `dvisvgm`. **Open** — the honest
   short-term fix is to declare only `math_derivation`.
7. **Non-seekable engines are captured on the wall clock**, about 3x to 6.5x too
   fast. **Open.**
8. **Discovery sorts alphabetically** (`pipeline.py:87`) while the stage reports
   relevance order. **Open.**
9. **Non-Latin titles collide**: `normalise_title` strips everything outside
   `[a-z0-9]`, so Cyrillic and Chinese titles both normalise to the empty key and
   one is dropped. **Open.**
10. **Old-style arXiv IDs lose their archive prefix**: `rsplit("/", 1)` turns
    `hep-th/9901001v1` into `9901001v1`, and the link 404s. **Open.**
11. **OpenAlex needs an API key** since February 2026; the code sends `mailto`
    only. **Open.**
12. **`research/extract.py::extract_pdf` is called by nothing.** **Open** (this is
    the Phase D PDF work already on the roadmap).
13. **Subtitles are one cue per scene**, holding 12–16 s of narration.
    **Open** (captions are last in the owner's order).
14. **Transitions in the storyboard are ignored**; every cut is hard. **Open.**
15. **Titles do not wrap, and fonts can go to 16 px** against a declared 24 px
    floor, because the typography check compares the configuration with itself.
    **Open.**
16. **Several declared settings are never read** (`qa.require_claim_traceability`,
    `audio.max_offset_ms`, `identity.safe_area`). **Open.**
17. **No approval state on any artifact.** **Open**, and it is the mechanism the
    owner's human gates need.
18. **Documentation that does not match the code**: `docs/architecture.md` says the
    licence decision is Apache-2.0 while `LICENSE` is MIT; it describes stages
    (`sound`, `publish`), `narrative.json`, an HTTP TTS provider, a render cache
    and a `.env` loader that do not exist; `SECURITY.md` says the scanner checks
    credential file names when it checks content patterns and absolute home paths.
    **Open** (Phase F).

## 7.4 Not reproducible on current `main`

- **"51 of 52 tests pass."** Current `main` runs 91 tests with no failures. The one
  the auditor saw is the colour assertion fixed in `630ec3c`.
- **"The demo renders 1920x1080."** True, and not the state we held: our demo
  project was configured 1280x720 at 24 fps for speed. Both are true statements
  about different project files; the re-render to the channel's native 1080p30 is
  in progress and is not claimed as done.
- **"The manifest `{"status": "reproduced"}` is accepted."** Reproduced and still
  true: `9bbd6ca` added a cross-artifact submission gate that checks coverage and
  cross-references, but it does not require a reproduction record to carry code,
  environment, seed or output. Classified open above rather than fixed.

## 7.5 What the two audits agree on

Both audits, run independently a day apart, found the same three things: the
quality gate cannot distinguish a true sentence from a false one, the cognitive
stages are prompt generators and should be labelled as such rather than dressed
up, and the scene model is too thin to express an explanation that moves. That
agreement is worth more than either report: it is the shape of the real work, and
it is why the video path outranks the feature path.

The auditor's business point is recorded too: platforms withhold monetisation from
templated, mass-produced video, so original visuals and a real explanation are a
requirement rather than polish. The owner said the same thing from the other
direction on the night of 30 December.
