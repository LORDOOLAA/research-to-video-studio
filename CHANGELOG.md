# Changelog

All notable changes to this project. Format: [Keep a Changelog](https://keepachangelog.com),
versioning: [Semantic Versioning](https://semver.org).

## [0.1.0] — unreleased

### Added
- Core: layered configuration, project state, versioned artifacts with JSON Schema
  validation, media primitives over ffmpeg, structured logging.
- Modules: discovery (arXiv, OpenAlex, Crossref with dedupe and provenance),
  evaluation (ten-axis rubric with mandatory justifications), curriculum (concept
  graph, prerequisite closure, placement), research (PDF extraction, claims ledger
  with provenance classes), story (script and storyboard checks), direction (scene
  specification and engine selection), audio (narration with measured durations),
  video (compositing, assembly, subtitles), QA (nine checks including measured
  acoustic sync), publish (kit and metadata validation, no upload).
- Adapters: built-in `svg` and `mock` engines, plus Manim, SeeCode, Anima, Anatomy,
  Factory and Teardown behind one contract.
- `tools/capture_frames.mjs`: deterministic seek-and-capture step with alpha.
- Demo episode: `examples/birthday-problem`, six scenes, numbers computed in exact
  arithmetic and traced through the claims ledger.
- Tests: unit, integration and end-to-end suites on the standard library runner.
- Documentation: architecture, installation, quickstart, testing, engines, ADRs,
  security, status.

### Known limitations
- Publishing upload is not implemented; the kit is produced and validated only.
- Manim, SeeCode, Anima, Anatomy, Factory and Teardown adapters are unverified in
  this repository's test environment (the engines are not installed there).
- The end-to-end fixture uses the mock engine and the tone provider; the watchable
  demo uses the SVG engine and is rendered by hand.

## Spec v2 — a second implementation read v1 and found seven defects

The first version of the act spec was reviewed against the studio's independent kit
before it ported anything. Seven defects came back, all real, all fixed here:

1. **Fourteen counters.** `count_{col}` was a member of the column collection, so every
   column got a counter at the same position, none of them dying. One counter is alive at
   a time now (`dies_next`: each dies when the next arrives), and the unit is a single
   object rather than fourteen.
2. **`plateau` was an undefined scalar.** It is defined by the `plateau` derived form, and
   a build check now refuses a plateau whose columns are not all the same height.
3. **`cue()` named no take.** The spec carries the narration artifact's path and sha256,
   and a cue against a different take refuses.
4. **`live_count` counted ids, not what is lit.** It now counts the objects of named
   collections that exist at that moment: a predicate on time, not on a name prefix.
5. **A synthetic number with no ledger row.** Behaviours that put a number on screen must
   cite a claim, and a claim must have a class and a locator.
6. **Expression-versus-literal was unstated.** A field's type decides: numeric fields take
   a number or an expression, text fields are literal unless they name a binding.
7. **Two camera timing mechanisms.** `t_word`/`scene` are refused; a camera key is
   `t: "cue('scene', 'word')"`, so there is one mechanism.

Per-object provenance keeps its hash: the expander hashes the expanded source string, so
the act model's guard still runs rather than being relaxed to let the spec through.

That list is the argument for the format, not against it. A spec read by one
implementation is a spec with one implementation's blind spots.
