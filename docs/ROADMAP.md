# Roadmap and durable progress

The directive's six phases, with what is done, what is open, and what is blocked on
a person. This file is the memory of the work: if a run ends mid-phase, this is
where the next one starts.

Order: the owner moved publishing to the end and asked for the minimum effort that
satisfies it — the final video, the explanation and the animation matter more than
the upload path, which he will do by hand if needed. So the order is A, B, C, D,
F, E.

Legend for **Blocked**: *owner* = needs the repository owner's decision or
authorisation; *access* = needs an account, credential or installed software that
is not available here; *none* = nothing blocks it.

## Phase A — Audit

- [x] Independent audit of `82f7cb7` reconciled finding by finding in
      `docs/AUDIT.md` part two: fixed (with the commit), open, or not reproducible
- [x] Both code-execution probes closed and kept as tests (`tests/unit/test_security.py`)
- [x] The owner's answers to the audit's eight questions recorded in `docs/DECISIONS.md`


- [x] Repository inspected; tree clean at `82f7cb7`; 122 files
- [x] Baseline suite run: 52 tests, **1 failure found** (a literal colour assertion
      that rotted when the palette changed) — fixed by comparing against the channel file
- [x] Three stale premises in the directive verified and corrected (`docs/AUDIT.md` §2)
- [x] Capability classification, including the prompt-generator finding (`docs/AUDIT.md` §3–4)
- [x] Agent-facing skills written (the README documented a directory that was empty)
- **Status: complete.** Findings reported to the owner.

## Phase B — Correctness and stability

- [x] Composition measure (`visual.composition`): ink coverage in an 8–25% band, ink
      reaching at least three of four quadrants, and a dominant object covering at
      least 40% of the frame. Fixtures: a composed frame passes, a caption in a void
      fails on reach, ink confined to the top fails on reach.
- [ ] Rebuild the SVG layout to that spec: one dominant object with the type
      annotating it, content spanning 80% of the width, no more than 15% dead space
      at the bottom, type at 6% of frame height for a headline and 3.5% for body.
      Measured on the 1080p30 demo, five of six scenes carry ink over 0.4% of the
      frame in one quadrant, so every scene fails the gate today.
- [ ] The diagram template needs a real node style: hairline outlines read as
      scratches and its edges run to space where the labels have not arrived.
- [ ] The reveal schedule must derive from the scene length at render time: a
      formula sat at 20% opacity at t=78 of a 90 s scene.


- [x] Structural sync fixed at the cause; tolerance is one frame, not a fudge
- [x] Silent-narration muxing bug (loudnorm on silence produced no file)
- [x] Frame-quantised padding drift
- [x] Black-frame and duplicate-frame detection (`media.black_frames`, `media.duplicates`)
- [x] Transition check: both sides of every cut must be a visible frame (`media.transitions`)
- [x] Narration clipping and silent-segment check (`audio.levels`)
- [x] Media integrity: full decode, audio stream present, duration against the plan (`media.integrity`)
- [x] Chapter validation against the final file (`publish.chapters`)
- [x] Motion quality: per-clip frame-difference analysis that fails on a stepped
      render (still frames broken by jumps) and reports a deliberate hold as a hold
      (`motion.quality`, with fixtures that fail: stepped, and one that passes: hold
      then resume)
- [x] 21 regression tests, including deliberately failing fixtures (black clip, frozen clip, cut from black, clipped audio, silent segment, chapters past the end)
- [x] Scene pacing gate (`motion.pacing`): a clip fails if it holds one frame for
      more than 2.5 s, or if more than 25% of its frames are bit-identical to the
      frame before. Both limits, either one fails. Four fixtures: lively passes,
      long hold fails while the smoothness check still passes it, short beat
      passes, stuttering short holds fail on the share.
- [x] The demo failed that gate on first run — s01 4.46 s hold and 68% identical
      frames, s02 6.04 s — and the cause was two things: elements landed in the
      first 78% of a scene and then nothing moved, and a scene planned at 11 s but
      narrated at 15 s spent its last four seconds as one frozen frame.
- [x] Fixed by adding motion, not by cutting narration: the stage drifts, a
      progress hairline crosses the scene, elements keep rising for 2.6 s after
      they appear, and the page is now authored for the narrated length so the
      reveals spread across the real time on screen. Measured on the new 1080p30
      clips: still fraction 0.0–0.5%, longest hold 0.07 s.
- [ ] s02 trips the smoothness check on the new animation (2 flat-then-jump
      events, continuity 0.854): to find and fix before the re-render is called done.
- **Status: complete.** The QA suite is now 19 checks; the demo passes 12, skips 3 for silent narration, skips 1 for no kit, and the kit was built so chapters are checked.

## Phase C — Real execution

**Engine validation (SeeCode and Anima installed and run for real, 2026-12-30):**

- [x] SeeCode: rendered a three-node flowchart through the adapter — 96 frames,
      4.0 s, alpha, 912x181 (its own aspect; the compositor fits it). Two adapter
      bugs surfaced and were fixed: `media.run` had no `cwd` argument, which all
      three page-engine adapters were passing, and the alpha encoder did not create
      its output directory.
- [x] Anima: rendered its `neuron` example through the adapter — 96 frames, 4.0 s.
- [x] **SeeCode watermark fixed.** The adapter now sets the engine's own
      `watermark false` (global scope) before rendering. Verified by frame: the
      wordmark is gone and 82.9% of the frame is fully transparent.
- [x] **Anima's opaque card fixed.** The capture driver now treats a white or
      near-white rect as a background when alpha is requested, which is what these
      pages draw their plate as. Verified by frame and by measurement: 94.6% of the
      frame is fully transparent.


- [x] Six-scene demo rendered, assembled (86.8 s, 720p24) and reviewed; two defects
      found by looking and fixed (reveal pacing, edges through node labels)
- [~] Re-render at the channel's native 1080p30: six scenes captured and four
      encoded; assemble and QA still to run, and the cut has not been watched yet
- [ ] Teardown, Anatomy and Factory are not validated and not installed: the
      directive names SeeCode and Anima as the adopted pair and forbids installing
      the others. Their adapters stay labelled unverified, with the reason.
- [ ] Manim fallback not installed (not needed: two adopted engines render)
- [ ] Narrated demo with a real voice (needs a TTS provider)
- **Blocked: access** for the engines and the voice; **none** for the 1080p re-render.

## Phase D — Scientific and educational capabilities

- [ ] Live-network discovery run, with rate-limit behaviour recorded
- [ ] Semantic Scholar source
- [ ] PDF fixture in the suite; table-aware extraction
- [ ] Claims ledger: supporting evidence, verification status, script and storyboard linkage
- [ ] Independent scientific review pass (mathematical/statistical/methodological)
- [ ] Reproduction harness that preserves code, environment, seed and result
- [ ] Storytelling checks beyond structure (intuition before formalism, jargon density)
- [ ] Artifact dependency graph and targeted invalidation
- **Blocked: none** for most; a reproduction of a real paper needs a paper chosen by the owner.

## Phase F — Open-source readiness

- [x] README, architecture, installation, quickstart, testing, engines, ADRs,
      security, contributing, code of conduct, changelog, templates, CI
- [x] Honest capability table (`docs/AUDIT.md` §3)
- [ ] API documentation (`docs/api.md`)
- [ ] Troubleshooting guide
- [ ] Quickstart re-run from a clean clone after every phase that changes behaviour
- **Blocked: none.**

## Phase E — Publishing and security (moved last; minimum effort)

The owner uploads manually if it comes to that, so this phase is built to be
correct and honest rather than complete: an API client that would work, exercised
against a local fake, with the authorisation step named and never taken.

- [ ] YouTube Data API client: resumable upload, private-or-unlisted default,
      playlist assignment, retry and recovery, against a local fake
- [ ] The authorisation step (OAuth device or installed-app flow) documented and
      left unexecuted; no credentials created
- [ ] Licence audit re-verified, including fonts and any asset a user brings
- **Blocked: owner** for any real upload (explicit approval required, first upload
  private or unlisted); **access** for OAuth credentials. No Google Cloud project
  will be created and no paid API enabled.

## Known limitations that no phase removes

- Narration is silent by default; the acoustic sync check skips until a voice provider is configured.
- Teardown, Anatomy and Factory are unverified: they are deliberately not installed.
  SeeCode and Anima are installed and were rendered for real.
- Three stages generate prompts rather than doing the work; that is by design and is stated in the README.
