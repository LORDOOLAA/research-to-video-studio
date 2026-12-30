# Audit: environment and third-party engines

Status: **evidence gathered 2026-12-30**, before any implementation. Everything below was
verified by running or reading the source in this environment, not taken from an earlier report.

## 1. What this machine actually provides

Checked by running each binary and importing each module.

| Capability | Present | Notes |
| --- | --- | --- |
| Python | 3.10.12 | Standard library only is the safe baseline for the core. |
| Node.js | 22.24.0 (npm 10.9.9) | Required by five of the six visual engines. |
| ffmpeg | 8.1.3 | Video assembly, frame extraction, loudness measurement. |
| sox | present | Audio inspection in tests. |
| ImageMagick (`convert`, `magick`) | present | Frame inspection, contact sheets. |
| Google Chrome | present (`google-chrome`) | Headless capture for HTML-based engines; SeeCode exports through it. |
| Fonts | 2221 installed | Typography checks can measure real metrics. |
| pytest | **absent** | Tests use the standard library `unittest` runner so the suite runs with no install. |
| Manim | **absent** | Adapter is written against its CLI and marked *unverified here*. |
| Playwright | **absent** | Teardown's capture path needs it; adapter marked *unverified here*. |
| piper / espeak-ng / festival | **absent** | Local TTS is a provider the user installs; the framework ships a silent timing provider that needs nothing. |

Package registries (npm, PyPI) are reachable. Nothing in this project requires an install to
run its tests: the core is Python standard library, and the one visual engine verified end to end
here (SeeCode) declares zero dependencies.

**Implication for the design:** the framework cannot assume Manim, Playwright, or a TTS binary.
Every engine and provider must declare its own requirements and be skippable. The test suite must
pass on a machine with only Python and ffmpeg.

## 2. The six visual engines

All five GitHub repositories were cloned at the commits below and read. Licences were read from the
`LICENSE` file in each repository, not from a badge.

| Engine | Repo | HEAD (2026-12-30) | Licence | Deps | What it actually is |
| --- | --- | --- | --- | --- | --- |
| Teardown | elvarofficial/teardown | `a91262a` 2026-10-31 | MIT | playwright, three, esbuild, 2 fonts | 3D machine simulators as one offline HTML page, plus a frame-accurate capture harness |
| Anatomy | wheresryan22/anatomy | `1482e84` 2026-10-18 | MIT | none (Node ≥ 20.10, Chrome for checks) | Isometric SVG/WebGL figures built from a per-example `build.mjs`; prints A4 PDFs |
| Factory | AirsupHQ/factory-skill | `9fde755` 2026-10-13 | MIT | none | Discrete-event factory simulation in one HTML page, `spec.js` → HTML |
| SeeCode | Aryanutkarsh/SeeCode | `827744b` v0.6.7, 2026-12-25 | MIT | none | JSON spec → animated diagram HTML; real CLI with render/validate/export/import |
| Anima | Garinmckayl/anima | (cloned) | MIT | none (Chrome for capture) | Biology figures; ships an `ani` CLI with a JSON schema, validate/render/export/patch |
| Tinycharts | april-zhu.com/tinycharts | site read 2026-12-30 | **Free tier is non-commercial** | n/a | Website-distributed skill; 9 chart types free, 28 + commercial use on Pro ($34.90) |

### 2.1 What each one really exposes

This is the part an earlier summary would have got wrong: **they are not a family of CLIs.**
Only two of the five expose a command that takes a spec and returns a file. The rest are
*agent skills*: a `SKILL.md` plus a kit of modules that an agent reads and writes code against.

- **SeeCode** — the most CLI-shaped. `node skills/seecode/scripts/seecode.mjs` supports
  `render`, `validate`, `types`, `export` (svg/png/gif/mp4/webm/pdf), `import` (Mermaid, Graphviz,
  draw.io, OpenAPI, SQL and more), `scan`, `brand`, `doctor`. Specs are compact JSON with coarse
  placement (`row`/`col`); layout, edge routing, animation steps and collision checks happen inside
  the renderer. It ships 45 diagram types and a schema directory. Verified working here (see §3).
- **Anima** — ships `ani/bin/ani.js` with a versioned schema (`ani-0.1.schema.json`),
  `validate`/`render`/`export-html`/`patch`/`review`, plus a `test/` suite run with `node --test`.
  Figures are built as an `.ani` source document rather than free-form code.
- **Anatomy** — no top-level CLI. Each example is a directory with `build.mjs` that emits a
  standalone HTML page; `--audit` proves geometric invariants (no interpenetration, correct
  painter's order). Integration means "generate a build script from the kit and run node".
- **Factory** — same shape: a `spec.js` describing the line, rendered by `runtime/*.js` into one
  HTML page, with a real discrete-event simulation driving every number on screen.
- **Teardown** — `sims/build.mjs` builds a simulator from `main.js`, and `sims/capture.mjs` is the
  interesting half: it steps `window.SIM.render(t)` frame by frame in headless Chromium, pipes
  screenshots to ffmpeg, and can emit a tiled review sheet (`--stills beats`, `--stills every:0.2`).
  Its documented contract for any HTML page is `window.seek(seconds)` plus a `?render` flag.
- **Tinycharts** — distributed as a tarball for an agent's skills directory. Its own pricing table
  states commercial use is Pro-only. **Decision: not a dependency.** It may be described in the
  documentation as an optional external engine, with the restriction stated, but no code path in
  this repository may require it.

### 2.2 The contract that actually generalises

Teardown's `window.seek(t)` + SeeCode's `export` + Anima's `export-html` all point at the same
denominator: **a deterministic, seekable HTML/SVG artifact plus a headless-browser capture step.**
That is the interface worth standardising, because it covers every browser-based engine without
each adapter inventing its own video path. Engines that render their own video (Manim) sit beside
it under the same result type.

### 2.3 Bundled assets and their licences

Licences of *code* are not enough; the user asked about bundled assets and models too.

- **Teardown** ships 12 `.ogg` samples. `sfx/samples/SOURCES.md` records each as **CC0 1.0**, with
  the Freesound page checked on 2026-10-18 and the author named per file. CC0 permits
  redistribution. The samples came via `Barty-Bart/motion-graphics` (MIT).
- **Factory** vendors `three.js` as `vendor/three.bundle.js` with its MIT licence in
  `vendor/LICENSE-three.txt`. Attribution must be preserved if that file is ever copied.
- **SeeCode** bundles `gifenc`, `mp4-muxer`, `webm-muxer` (all MIT) and loads them from jsDelivr at
  runtime for in-browser export. Fonts (Fraunces, IBM Plex) are **not** shipped: they load from
  Google Fonts under the SIL Open Font License 1.1, and only a glyph subset is embedded in SVG
  exports, which the OFL permits.
- **Anatomy / Anima / Factory** ship example HTML and `.webp`/`.jpg`/`.gif` media produced by the
  projects themselves. Anima's examples reference PubChem records for skeletal formulas.
- **No models, no weights, no API keys** are bundled by any of the five.
- **No engine requires a paid service.** All five run locally. Tinycharts Pro is the only paid
  tier encountered, and it is excluded.

**Implication:** none of these engines can simply be vendored into this repository. Each stays an
external, user-installed tool addressed through an adapter, which also keeps their licences and
attribution with their own code. This repository ships adapters and documentation, not copies.

## 3. What was verified by running, not by reading

| Check | Result |
| --- | --- |
| `seecode doctor` | `ok`, node ok, render ok (no dependencies), encoders bundled, browser `google-chrome`, mp4 via Chrome H.264 |
| `seecode render examples/specs/process/data-flow.json` | 6 nodes, 5 edges, motion `trace`, 9 steps, 182 KB HTML |
| `seecode export --formats png` | 1984×876 PNG, 75 KB |
| Repo clones | all five cloned successfully at the HEADs above |

Everything else in the table is read from source and marked accordingly. Manim, Playwright and
Teardown capture, and any TTS provider other than the silent one, are **unverified in this
environment** and are labelled that way wherever they appear.

## 4. Consequences for the design

1. Core orchestration must not import any engine. Adapters are subprocess boundaries with declared
   requirements and a uniform result type.
2. The one interface shared by browser engines is "produce a deterministic seekable artifact", so
   the capture step belongs to the compositor, not to each adapter.
3. Absent tools must degrade to a *skip with a stated reason*, never to a silent success.
4. The test suite must be runnable with Python and ffmpeg alone, with every external engine covered
   by a mock adapter that satisfies the same contract.
5. Tinycharts stays out of the dependency graph and is documented with its restriction.
