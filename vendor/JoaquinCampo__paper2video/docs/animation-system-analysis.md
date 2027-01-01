# Paper2Video Animation System — Deep Analysis

> Analysis date: 2026-02-16
> Status: Living document — update as the system evolves

## Pipeline Overview

```
Paper/Repo → Script → Narration TTS → Animation Spec → Scene Timeline → Render → Audio Mux → QA
              (P1)      (P2 Kokoro)     (P3 Claude)     (P4 determ.)    (P5 Claude)  (P6)     (P7)
```

| Phase | Type | Input | Output | Parallelism |
|-------|------|-------|--------|-------------|
| 1 | Agentic (Claude) | Paper/repo | `video_script.jsonl` | Single |
| 2 | Deterministic (Kokoro TTS) | Script | `narration_timeline.jsonl` | Single |
| 3 | Agentic (Claude) | Script + timeline | `animation_spec.jsonl` + 3 more | 10 workers |
| 4 | Deterministic | Narration + plan | `scene_timeline.jsonl` | Single |
| 5 | Agentic (Claude) | Timeline + spec | `.mp4` clips | 10 workers |
| 6 | Deterministic (ffmpeg) | Clips + narration | Muxed video | Single |
| 7 | Deterministic (ffprobe) | Final video | QA report | Single |

### Key data contracts

All inter-phase communication uses JSONL with strict Pydantic models:

- `video_script.jsonl` — `video_meta`, `chapter`, `segment`, `bridge`, `recap`, `outro`
- `narration_timeline.jsonl` — `timeline_meta`, `beat` (start_sec, end_sec, text)
- `animation_spec.jsonl` — `animation_spec` (learning_objective, scene_actions, visual_template)
- `animation_plan.jsonl` — `plan_meta`, `shot` (beat_start_id, beat_end_id)
- `scene_timeline.jsonl` — `scene_timeline_meta`, `scene_timing` (run_time_sec)

## Skills Architecture

### Cinematography (14 principles)

1. **Visual continuity** — morph/transform between scenes, never cut
2. **Liveness** — updaters keep objects alive (position tracking, reconstruction, ambient motion)
3. **Spatial metaphors** — show concepts as animated flows, not labeled boxes
4. **Equations** — write formulas with Tex, highlight terms, morph derivations
5. **Frame-filling** — use full 14.22x8 units (1920x1080), move camera
6. **Draw, don't pop** — ShowCreation for paths, Write for text, FadeIn for labels
7. **Layered timing** — overlap animations with `time_span=(start, end)`
8. **Pacing** — hold on key reveals (1.5-3.0s waits)
9. **Color language** — consistent encoding (same concept = same color throughout)
10. **Three-act structure** — Setup → Development → Payoff
11. **Information density** — side-by-side panels, progressive reveal
12. **Progressive opacity** — active=1.0, context=0.25
13. **Data-driven visuals** — real values with color encoding
14. **Spatial budget** — zone the frame, never overlap, clean annotations

### PP Brand ("Warm Premium")

```python
BG_DEEP       = "#0D0B10"   # Warm near-black (NOT pure black)
BG_SURFACE    = "#1A1620"   # Elevated surface
BG_ELEVATED   = "#241F2C"   # Highest elevation
AMBER         = "#D4A039"   # Primary accent
AMBER_LIGHT   = "#F0C95C"   # Active/highlight
AMBER_DARK    = "#A07828"   # Muted
LAVENDER      = "#8B7EC8"   # Secondary accent
LAVENDER_LIGHT= "#AEA3DC"   # Light variant
POSITIVE      = "#6BAF6E"   # Success
NEGATIVE      = "#C75D4A"   # Error
TEXT_PRIMARY   = "#F0E6D8"   # Warm off-white (NOT pure white)
TEXT_SECONDARY = "#9A8F82"   # Annotations
TEXT_MUTED     = "#5A5260"   # De-emphasized
STROKE_DIM     = "#3A3240"   # Grid lines, borders
```

Typography: DM Sans (headlines), JetBrains Mono (code), Tex (math).
Signature: Amber glow on key elements, backstroke in BG_DEEP, amber underline title cards.

### Template Vocabulary (Phase 3 → Phase 5)

| Template | Strategy | Default choreography |
|----------|----------|---------------------|
| `title-hook` | Contrast reveal | Expectation vs reality mismatch |
| `concept-intro` | State map | Lay out entities and roles |
| `problem-contrast` | Problem frame | Baseline vs target behavior |
| `definition-card` | Core object notation | Object + visual cue |
| `worked-example` | Stepwise transform | Minimal example, step through |
| `mechanism-flow` | Causal flow | Animate direction through stages |
| `equation-build` | Symbol-to-process | Build term-by-term |
| `results-plot` | Trajectory interpretation | Animate curves with phases |
| `limitations-callout` | Scope boundaries | Show assumptions break |
| `recap-summary` | Causal consolidation | Collapse to compact map |
| `transition-bridge` | State handoff | Freeze persistent, fade rest |

## Honest Assessment of Current Output

### What works

- **Architecture diagrams** — pipeline flows (Home Mixer → Thunder → Phoenix → Blender) are clean
- **Decomposition scenes** — CandidatePipeline with Source → Hydrator → Filter → Scorer → Selector
- **Data flow animations** — ThunderServiceImpl fan-out with concurrent arrows per user
- **Two-tower layouts** — User Tower / Candidate Tower side-by-side compositions

### What doesn't work

#### 1. "Labeled boxes on black void" anti-pattern
Most scenes default to rounded rectangles with text labels centered on black. This is PowerPoint, not 3b1b. The cinematography skill explicitly says "spatial metaphors over labeled boxes" — but the agent falls back to boxes constantly.

**Examples:** c5_header ("Phoenix Ranking Model" box), bridges ("For You Pipeline" box row), "PhoenixScorer" giant box.

#### 2. Massive wasted frame space
Most frames are 60-80% empty black. The skill says "fill the frame" — agents don't.

**Examples:** c4_header at 10s (two tiny lines on black), c1_header at 5s (dot grid in top third only).

#### 3. No equations / no math
This is about a recommendation algorithm — there should be scoring functions, attention weights, softmax, dot products. Zero Tex objects in rendered output.

#### 4. Inconsistent color language
c1_header uses plain white (no brand). c1_s1 uses orange/blue/green/purple per component. c2 uses teal/cyan uniformly. c5 uses red. No global color key a viewer could track.

#### 5. No updater-driven liveness
Static frames suggest limited updater use. Objects appear, hold, more appear. Nothing breathes, tracks, or responds dynamically.

#### 6. Repetitive "zoom into box" choreography
Multiple scenes: show big container → zoom into component. Same move, every chapter.

#### 7. Weak bridge scenes
Bridges are minimal — a pipeline summary or a single component name. Should be the narrative connective tissue.

## Root Causes

1. **Phase 3 spec too abstract** — says "draw architecture block" but doesn't enforce spatial layout, motion vocabulary, or visual richness. Agent takes path of least resistance.

2. **No visual reference system** — agent has text descriptions of quality, no actual visual examples. Teaching painting by describing paintings.

3. **No cross-segment visual state** — each segment's agent runs independently. Color assignments, positions, style constants don't persist.

4. **Phase 5 agent overloaded** — must simultaneously understand manimlib API, respect brand, follow cinematography, hit duration ±150ms. Duration dominates; everything else degrades.

5. **No post-render visual QA** — Phase 7 checks streams/sync but nobody checks "does this frame look good?"

## Improvement Roadmap

### Tier 1: Component Library (highest ROI) ← ACTIVE

Pre-built, tested, brand-compliant manimlib functions that agents compose rather than invent:

```python
from p2v_components import (
    architecture_block,       # titled rounded rect with accent top edge
    pipeline_flow,            # left-to-right arrow-connected blocks
    fan_out_arrows,           # animated concurrent dispatch
    scoring_equation,         # Tex with term highlighting
    training_curve_axes,      # pre-styled axes for loss/accuracy
    two_tower_layout,         # user tower + candidate tower
    attention_arc_set,        # weighted arcs between tokens
    code_highlight_panel,     # syntax-highlighted code with pointer
    progressive_reveal,       # staggered fade-in of group
    weight_matrix_heatmap,    # colored grid with value encoding
)
```

### Tier 2: Visual State Protocol

Define `VisualState` flowing between segments:
- Active objects + positions
- Color assignments (concept → color)
- Camera position/zoom
- What the viewer has seen

Phase 5 receives `enter_state`, must produce `exit_state`. Structural continuity.

### Tier 3: Template-Specific Scene Scaffolds

Not just template names — actual code skeletons per template. Agent fills domain content into structural skeleton that guarantees layout quality.

### Tier 4: Post-Render Visual QA

Vision model checks rendered frames:
- Frame utilization (% non-black)
- Brand compliance
- Text readability (backstroke, no overlap)
- Object density
- "Labeled boxes" detector

### Tier 5: Multi-Pass Rendering

Split Phase 5:
1. **Layout pass** — write code, render low-quality, extract keyframes
2. **Polish pass** — review keyframes against checklist, improve, re-render

## Key Files

| Path | Role |
|------|------|
| `src/paper2video/cli.py` | CLI entry point |
| `src/paper2video/orchestrator/runner.py` | DAG execution, resume |
| `src/paper2video/render/phase5.py` | Segment codegen + render |
| `src/paper2video/timing/phase4.py` | Scene timeline + QA |
| `src/paper2video/animation/phase3_agentic.py` | Animation spec generation |
| `src/paper2video/narration/phase2.py` | TTS via Kokoro |
| `src/paper2video/contracts/models.py` | Pydantic contracts |
| `.codex/skills/manimlib-animations/cinematography/SKILL.md` | Craft principles |
| `.codex/skills/manimlib-animations/brand/SKILL.md` | PP visual identity |
| `.codex/skills/manimlib-animations/patterns/SKILL.md` | 23 patterns + anti-patterns |
| `.codex/skills/manimlib-animations/ml-visuals/SKILL.md` | ML-specific visuals |
| `.codex/skills/p2v-phase-5-template-render/SKILL.md` | Phase 5 requirements |
| `config/pipeline_steps.repo.claude.yaml` | Pipeline config |
