# A12 chancegrid, on the take-20 grammar

Status: brief, not built. Grounded in `lesson/scene_plan.json` (type `chancegrid`, act1), `audio/A12.wav` (8.85 s), the recorded sentence, and the source scene's own mode for this kind (`scenes/longform.py`, `chancegrid -> "chance"` = "one cell in ninety seven").

## The sentence

"For a table of ninety seven symbols, a blind guess is one cell in ninety seven. That is the floor the task allows, and it is not where our network ends up."

Three clauses, three beats. The last clause points forward to A14; A12 must not answer it, only leave the door open.

## The grammar (fixed by the accepted take)

- The object exists at frame one. No fade in, no black frame at the head.
- It transforms rather than being replaced. The 97x97 table is the same table that rolls into the cylinder later; A12 uses it as a table and never re-draws it as a new object.
- The camera moves for the whole duration and no second is empty.
- The accent row means one thing only: the guess. Amber never marks anything else in this act.
- Dot screen radius is capped in pixels as well as by the pitch ratio (about 10 px at 1080), so a close-up opens the lattice instead of growing golf balls.

## Beats against the narration

1. Frame one to "ninety seven" (about 0 to 3.6 s, exact word times to be measured from `audio/A12.wav`): the 97x97 table is on screen, flat, filling the frame, the camera drifting slowly across it. The table is the symbol table; 97 columns, one per symbol.
2. "a blind guess is one cell in ninety seven": the camera settles over one column and that column's cell at the top row takes the accent. One amber dot among 9409. The number on screen is the count, not a printed fraction: the frame is the 97.
3. "That is the floor the task allows": the camera pulls back until the whole table is legible as a floor, the single amber dot still the only accent. If a figure is printed it is 1/97 = 0.0103, from `paper/CLAIMS.json` and the episode spine, never from arithmetic done on screen.
4. "and it is not where our network ends up": hold. No new object, no arrow, no promise. The cut to A14 carries the contrast.

## What to measure before delivery

- The four take-20 conditions at 390 px every second: complete-in-frame gaps within ten percent of each other or exceeding on both sides; nothing empty; accent present; dot radius under the pixel cap.
- The amber dot's position against the narration: the accent must be lit by the time the words "one cell" are spoken, measured from the word timings, not estimated.
- Every on-screen number against `paper/CLAIMS.json` C1-C13 and the ledger.

## Open, for the framework side

A12 needs one field the current spec has no place for: a per-cell accent selected by index (one cell of a 9409-cell grid), which is not the same as a row accent. If the expander does not carry it, it must refuse the spec rather than drop the field. Raise it with the framework agent before the build, not after.

## Status, 18:01

`spec.json` written in the framework's proven shape (no new fields, no fork): the 97x97 `cells` collection, the accent as one overlay object outside the collection positioned by `selection`, a label, and four camera keyframes carrying the take's move (close and drifting, then pulling back until the whole table is the floor). Provenance declares rows and cols as derived from the 97-symbol task and the selection as synthetic until it is bound.

Three things are not done, and two of them are questions rather than work:

1. Word timings. `lib/timing.py` consumes an alignment file with per-beat start and end, and `regimes-b18/narration.json` holds per-word times, but I have not located the tool that produces them from a wav. Until it is found, the accent's `born` time is a guess against an 8.85 s recording, which is exactly what the brief says not to do.
2. Which matrix the selection is the argmax of. A12 is about chance, not about a chosen cell: every cell is equally likely, so an argmax of the table would be a property of the data and not of the act. If the argmax belongs to a different matrix (the ledger, the training counts), it needs naming before the accent is bound to it.
3. The look. The accepted take draws the table as round dots at a third of the pitch. The proven spec pattern draws rects at step minus 2, which nearly touch. Rendering A12 from the spec as written gives chunky squares where the take has a dotted lattice, so the same object would change costume between the take and the act.

## The aligner, rebuilt (18:02)

There is no git repository at /workspace/studio, so the history route was closed. Rebuilt the minimum main authorised, in `acts/chance-a12/alignment.json`:

- RMS energy, 10 ms hop, 25 ms window on the 24 kHz mono wav (8.85 s). Speech sits at -6 to -11 dB, silence at -47.
- Threshold -30 dB, gaps under 50 ms merged, segments under 40 ms dropped: **8 phrases detected**.
- Verification against the sentence: 32 words, and the words are allocated to the 8 measured phrases as 9, 9, 2, 2, 2, 5, 2, 1 = 32. The phrase boundaries are measured; the word times inside a phrase are derived by character length, because this recording does not pause between words.
- Both allocation methods tried (proportional by speech time, and per-phrase by character length) put "one" at 3.04 s and "cell" at 3.23 s, inside the measured phrase 2.57-4.84.

So the accent's born time is 3.0 s, with the honest bound: certain to be inside 2.57-4.84, and within about a fifth of a second of the word if the phrase is spoken evenly. If that is not tight enough for the cut, the accent lights at 2.57 s, the start of the measured phrase, which is certain to be at or before the word and never late.

## Renders, 18:06

v1 and v2 rejected at 390 px: the lattice was twice the take's pitch, so the table read as a starfield, and the marked cell drifted to the right edge and became a speck. v3 (`take_a12_v3_1806.mp4`, `page.html`) fixes both: camera at 3500 falling back to 5600 so the pitch is 12 px then 7.5 px at 390, the pull-back centred on the cell itself so it holds the frame centre at (194,109) against a frame centre of (195,109.5), and an amber ring at 2.8 dot radii arriving on the same hard cut at 2.9 s. Measured every second: fill 98-100 percent, gaps 0-7 px, bright 6.0-7.3 percent, amber present 2.9 s to the end.

The depth-shading reference went from 2400 to 5000: at the far end the lattice had dimmed to 0.3 percent bright, which is a floor nobody can see.

Open: whether the marker is a ring or the crosshair A14 already uses. And the page is dots while `spec.json` still says rects - the spec is rewritten only when the framework's deformation work lands, since the diff is expected to be exactly the roll, the orbit and the row accent.
