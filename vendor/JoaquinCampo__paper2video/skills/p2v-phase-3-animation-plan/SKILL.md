# p2v-phase-3-animation-plan

Use this skill to generate intent-aware animation data for one script segment.

## Goal

Given one segment context (prev/current/next), produce visual instructions that:

1. Complement narration (do not mirror text with subtitles).
2. Preserve explicit continuity (`continuity_in`, `continuity_out`).
3. Provide review notes (informational only, not a blocking quality gate).
4. Select one valid visual template for shot planning.
5. Produce scenes that are complex enough to teach, not generic placeholders.

## Output Contract

Return exactly one JSON object and nothing else. Required keys:

- `segment_transformations`: `list[str]` (non-empty)
- `transition_to_next`: `str`
- `learning_objective`: `str`
- `misconception_target`: `str`
- `cognitive_operation`: `str`
- `visual_teaching_strategy`: `str`
- `visual_objective`: `str`
- `scene_actions`: `list[str]` (non-empty)
- `forbidden_patterns`: `list[str]`
- `evidence_of_understanding`: `list[str]`
- `review`: object (informational only)
  - `continuity_score` (0..1)
  - `didactic_score` (0..1)
  - `visual_clarity_score` (0..1)
  - `narration_duplication_score` (0..1, lower is better)
  - `pass` (bool)
  - `notes` (`list[str]`)
- `shot`: object
  - `visual_template` (`str`, from allowed set passed in prompt)
  - `visual_intent` (`str`)

## Quality Rules

1. Visuals must explain causality and state transitions using objects, transforms, and minimal labels.
2. Avoid long on-screen prose and avoid re-stating narration sentence-by-sentence.
3. Include explicit actions that can be rendered in Manim.
4. Keep continuity strict: respect required `continuity_in` and `continuity_out` from the prompt.
5. `scene_actions` should contain 3-6 beats.
6. Every scene action must use exact structure:
   - `Beat N | Objects: ... | Motion: ... | Didactic purpose: ... | Continuity: ...`
7. `Motion` must describe concrete animation verbs and state change (for example: transform, morph, draw, trace, highlight, zoom, rotate, fade, grow).
8. Prefer at least one beat that exposes a misconception and then corrects it.
