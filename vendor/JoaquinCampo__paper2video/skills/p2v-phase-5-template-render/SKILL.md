# p2v-phase-5-template-render

Use this skill to generate and render one manimlib animation segment.

## Objective

Given segment context, write a manimlib Scene class, render it with manimgl, and iterate until a valid .mp4 clip is produced.

## Workflow

1. Write the scene `.py` file to the specified `source_path`.
2. Render it by running the manimgl command provided.
3. If manimgl fails, read the error, fix the code, and retry (up to 5 attempts).
4. The task is done when the `.mp4` file exists at the expected location.

## Hard Requirements

1. Define exactly one class with the specified name inheriting from `Scene`.
2. Include `from manimlib import *` at the top.
3. Implement `construct(self)` with the full animation.
4. Total animation duration must match `run_time_sec` within +/- 0.15s.
5. Use visual animations (geometric, diagrammatic, transforms) — not subtitle text.
6. No external assets, no file I/O, no network calls.
7. No interactive elements (no mouse/keyboard handlers).

## Quality Bar

1. Prefer geometric and diagrammatic visual moves over text.
2. Didactic intent should be visible through state changes and transforms.
3. Keep continuity with previous/next segment context where noted.
4. Use camera movement and spatial layout to fill the frame.
