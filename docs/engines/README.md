# Visual engines

Every engine sits behind one contract:

```python
class EngineAdapter(Protocol):
    id: str
    capabilities: Capabilities
    def probe(self) -> ProbeResult: ...
    def plan(self, scene: dict, identity: dict) -> EnginePlan: ...
    def render(self, scene: dict, ctx: RenderContext) -> RenderResult: ...
```

- `probe` answers *usable here?* — `usable`, `absent` or `unusable`, always with a reason.
- `plan` answers *can you do this scene, and how?* A refusal is normal.
- `render` returns a clip that exists, with its frame count and the facts QA needs.

## What ships

| id | Engine | Licence | Status in this repository |
| --- | --- | --- | --- |
| `svg` | built-in: seekable SVG page, captured with alpha | MIT | verified: rendered the demo's scenes |
| `mock` | built-in: ffmpeg geometry, for tests and first runs | MIT | verified |
| `manim` | Manim Community | MIT | written, not run here (Manim not installed) |
| `seecode` | SeeCode | MIT | written; the CLI itself was verified during the audit |
| `anima` | Anima | MIT | written, not run here |
| `anatomy` | Anatomy | MIT | written, not run here |
| `factory` | Factory | MIT | written, not run here |
| `teardown` | Teardown | MIT | written, not run here (needs Playwright) |

**Not supported, deliberately:** Tinycharts. Its free tier is non-commercial
(its own pricing table lists commercial use as Pro-only). It is excluded from the
dependency graph; a channel may describe it as an external tool, but no code path
here requires it.

## Adding one

1. Create `src/r2v/adapters/yourengine.py` with a class exposing `id`,
   `capabilities`, `probe`, `plan`, `render`.
2. Add `build(config)` returning an instance, and register the module in
   `src/r2v/adapters/registry.py`.
3. Add a page under `docs/engines/` stating its licence, what it needs, and what
   has actually been run.
4. Add it to the channel's `engines.allow` list.

Nothing else changes: the selector, compositor and QA checks are engine-agnostic.

## The capture step

Browser engines do not need to produce video. If a page exposes
`window.seek(seconds)`, `tools/capture_frames.mjs` steps it, screenshots each
frame with a transparent background, and the compositor paints the channel
ground. Pages driven by CSS or rAF can be captured on a wall clock with
`--seek 0`, at the cost of determinism.
