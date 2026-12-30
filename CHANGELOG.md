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
