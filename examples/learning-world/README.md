# The learning-world act

A reference act, and the thing every rule in the framework is tested against. It is
19.833 s at 1920x1080 and 30 fps, with narration, and it is deliberately small: one
table, one traced edge, one counter.

## What it demonstrates

**The table's lit edge IS the curve.** There is no chart beside the table. Cells fill
column by column, each column to a height taken from the accuracy at that step, so the
top of the lit region is the accuracy curve. The curve is then traced *on* the cells
rather than drawn next to them, and at the resolve the trace thickens into the curve
it already was. Same objects, one transformation, nothing appears and nothing is
discarded.

**Objects persist and transitions are transformations.** The 122 cells, 14 frontier
dots and 13 segments exist from `born` until `dies`. Scene boundaries are times on the
clock, not new pictures. The resolve changes `r` and `stroke-width`; it does not
replace the objects.

**The act's length comes from the voice.** Scene slots are `LEAD + measured read +
dwell`, quantised to whole frames at 30 fps. 14.72 s of speech becomes 19.833 s of act
in three scenes of 8.0, 5.5 and 6.33 s. Change the read and the act re-times itself.

**Cues land on words.** The narration script names, per scene, the word each motion
must land on. Word times are measured from the audio (silence detection for phrase and
sentence boundaries, length-proportional placement inside a phrase), and cue-driven
motion starts half a fade before the word, because a cell fading in over 0.6 s is
*seen* to arrive 0.3 s after its born time. Measured on the rendered frames: the climb
is visible +0.17 s after "move", the trace thickens +0.00 s after "curve", and the
plateau is still flat when "Most" arrives.

## How to rebuild it

The act itself is not committed. It is derivable from `specs/learning-world.spec.json`
and its narration, so the repository holds the declaration and the digest of the
expansion, and `specs/manifest.json` says how to regenerate it:

```bash
python3 tools/expand_specs.py --out build/acts   # writes every declared act
python3 tools/expand_specs.py --check            # compares each with its recorded digest
```

`build_act.py` is the hand-written version of the same act, kept on purpose: where the
loop and the declaration disagree, one of them is wrong.

Then render and mux, in `python3`:

```python
import json
from r2v.adapters.act import render_act
from r2v.adapters.voicetrack import place_voice
from r2v.core.config import DEFAULTS
from r2v.core.media import encode_png_sequence, mux_audio

act = json.load(open("build/acts/act-learning.json"))
narration = json.load(open("examples/learning-world/narration.json"))
wavs = {"a01": ".../a01.wav", "a02": ".../a02.wav", "a03": ".../a03.wav"}
render_act(act, DEFAULTS["identity"], "/tmp/act", fps=30, width=1920, height=1080, chunk=300)
place_voice(act, narration, wavs, "/tmp/act/voice.wav")
video = encode_png_sequence("/tmp/act/frames/frame_%05d.png", "/tmp/act/silent.mp4", 30)
mux_audio(video, "/tmp/act/voice.wav", "learning-act-voice.mp4")
```

## What is not verified

- **The audio is a reference take and it has not been checked by ear.** Nobody who
  built this listened to it. It is 14.72 s of speech, its pauses sit at sentence
  boundaries, and its loudness is normalised to -16 LUFS - all of which are
  measurements, not a judgement that it sounds right. Replace it with your own read;
  the script and the cue plan do not change, only the three files.
- **The numbers are synthetic.** `accuracy()` is a logistic curve, not a training log.
  The act proves the model, not a result. A real act reads the same structure from a
  log.
- **122 of 168 cells are lit at the end**, because the synthetic accuracy tops out at
  0.99. That is honest for this data and would be wrong for another.
- **The composition is bottom-left heavy** in the last frames: the table sits lower
  left, the counter lower right, and the upper right is empty ground. The camera moves
  without deciding what enters or leaves the frame, which is the question ADR 0006
  asks every act to answer.
