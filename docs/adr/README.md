# Architecture decisions

Short records of the choices that shape everything else.

## 0001 — Python standard library core, subprocess adapters

The core must run anywhere, including a machine with no package manager access.
Engines are external programs and are addressed over a process boundary, so their
dependencies never become ours. Consequence: no ORM, no HTTP client library, no
schema library; each of those is a small module here instead.

## 0002 — Artifact contracts, not a bundled model

Every stage reads named artifacts and writes one. Stages that need judgement write
a prompt packet and wait for a submission. Consequence: the framework needs no
model, key or paid service, and works with any agent that can write JSON.
Trade-off: the pipeline is not one button; it is a sequence with a human or agent
in the loop at the judgement steps.

## 0003 — Engines stay external; nothing is vendored

Five MIT engines were audited. None is copied into this repository: their
licences, attribution and update cadence stay with their own projects.
Consequence: adapters are thin and can break when an engine changes; `probe`
reports that rather than crashing later.

## 0004 — The compositor owns identity

Engines render; the compositor paints the ground, enforces the type scale and the
safe area, and measures the result. Consequence: a channel's look cannot fork per
engine, and an engine that paints its own background is measured rather than
trusted.

## 0005 — Licence: MIT

Chosen by the project owner so that anyone can take a piece and use it with the
least friction, including commercially. The dependencies are all MIT-compatible.
Tinycharts, whose free tier is non-commercial, is excluded rather than documented
as an optional requirement.

## 0006 — The act, not the scene: objects persist and a resolve keeps its ground

A scene model draws one page per scene, captures it and cuts to the next. Every
scene therefore starts from nothing, and the result is a slide deck however good
each slide is. The unit here is an act: objects exist from `born` until `dies`, a
scene boundary is a time on the clock rather than a new picture, the camera is
keyframes on the world, text is anchored to the object it names, and a transition
is a change to a property of an object that already exists.

Two constraints follow, and both are enforced in `build_act_page` rather than
written down as advice:

- **A resolve keeps its ground.** When one object resolves into another, the thing
  it came from stays on screen as the ground. The curve is not a second layer
  drawn over the table with a gap under it; it comes down onto the cells it grew
  from, and the last frame shows the two sharing an edge. The reason is that a
  resolve is a claim about a relationship, and a claim the frame does not show is
  a narration line pretending to be a picture. Two layers with a gap make the
  opposite claim: that the curve is a separate thing that happens to be nearby.
- **A summarising mark differs from its body in tone.** A traced curve in the same
  red as the cells it traces is invisible, and no other gate catches it: coverage,
  quadrant reach and object share are unchanged by a mark that is not there. Tone
  is the only thing that separates a summary from the body it summarises, so
  `mark_contrast` refuses a mark below 3:1 against any body it sits on or shares
  an edge with.

**A question the act has to answer, not a rule it has to satisfy.** After the
camera moves, what is in the frame that was not there before, or what left it? A
push into the subject that does not answer that question leaves the rest of the
frame empty and calls it focus: the learning act's last frame is bottom-left heavy
for exactly this reason, and the studio act drifts the other way. Sometimes the
emptiness is the point, and then it is an answer too, but it has to be one.
