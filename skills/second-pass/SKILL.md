---
name: second-pass
description: Turn a research paper into a 3Blue1Brown-style video for the Second Pass channel, by combining the projects in vendor/. Use when the owner asks for a video about a paper.
---

# Paper to video

Work in a project folder OUTSIDE this repo, for example `../grokking-video/`.
Read each listed file before its stage. Paths below are under `vendor/`.

## These rules beat anything in vendor/
- Spend nothing: no paid APIs, no rented GPUs. You are the model; where a file
  calls an external model with a prompt, follow that prompt yourself.
- No text-to-speech. The owner makes the audio in Gemini.
- Manim Community only. Never ManimGL (`manimlib`) code.
- Never publish, upload, email anyone, or push.
- Dark background. Colours and fonts come from the owner's private channel file
  (ask for its path). Never copy that file into this repo.
- Never invent a number, quote or result. Plot only data you produced by running
  code and saved. Never read points off a figure.
- Stop at every STOP and wait for the owner.
- If a step fails, show the error. Do not silently swap in a simpler method.

## 1. Research
Read the whole paper. Use
`marciob__skill-research-papers/research-papers/SKILL.md` and
`SunandBean__paper2video/references/error-types.md`.
Write `claims.md`: each claim, its place in the paper, and its conditions.
STOP: owner approves the claims.

## 2. Script
- `lgupta-mle__explanimator/src/research_viz/manim_generator/prompts/3b1b_explanation_prompt.txt`
- `devamsheth21__3b1b-video-skill/skills/explainer-video/references/pedagogy.md`
- `JoaquinCampo__paper2video/skills/p2v-phase-1-script/SKILL.md`

About 4 minutes, simple English, as numbered beats. Then grade it with
`.../prompts/3b1b_judge_prompt.txt` and fix every failure.
STOP: owner approves the script.

## 3. Storyboard
- `ayushnangia__paper-to-animation/rules/storyboard-design.md`
- `JoaquinCampo__paper2video/skills/p2v-phase-3-animation-plan/SKILL.md`

For each beat say what moves and which tool draws it (Manim unless step 5 says
otherwise). STOP: owner approves the storyboard.

## 4. Audio
Write one text file per beat. STOP: owner returns `audio/beat1.wav`, and so on.
Measure each with ffprobe. Audio sets the timing.

## 5. Scenes
Main route, in this order:
- `devamsheth21__3b1b-video-skill/skills/explainer-video/references/pipeline.md`
  and `manim-guide.md` (the build loop)
- `ayushnangia__paper-to-animation/rules/` (manim-script, text-rendering,
  scene-transitions, common-mistakes)
- `.../prompts/manim_code_generation_prompt.txt` (screen zones and overlap rules
  only; ignore its scene lengths, since audio sets timing)

Use another tool only where it clearly shows the idea better than Manim. Read
its own SKILL.md first:

| need | folder |
| --- | --- |
| box-and-arrow diagrams | `Aryanutkarsh__SeeCode` |
| 3D or isometric figures | `wheresryan22__anatomy`, `Garinmckayl__anima` |
| 3D machines | `elvarofficial__teardown` (slow without a strong GPU) |
| process simulation | `AirsupHQ__factory-skill` |

Render every clip at 1920x1080, 30 fps.

## 6. Draft and review
Render low quality, extract frames, check layout. If you cannot view images, say
so and give the owner the frame paths instead of claiming you checked.
Check pacing with `manoletre__explainer-video/SKILL.md` (screen leads the voice,
Pacing). STOP: owner watches the draft.

## 7. Finish
Render high quality, add each beat's audio, join with ffmpeg (re-encode so clips
from different tools match). Then check every spoken and shown number against
`claims.md`, using `SunandBean__paper2video/references/verification.md`.
STOP: owner watches the final video.
