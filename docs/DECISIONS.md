# Decisions

Choices the owner has made, with the date and where each came from, so that a
later reader does not reopen a question that has an answer. The independent audit
of 30 December asked eight of these; the owner answered all eight on 31 December,
through the main agent.

Anything not on this page is still open, and the roadmap says so.

## Language and audience

**English**, for the motivated learner the current episode already targets: someone
who wants the idea explained properly and will sit through twelve minutes for it.
*31 Dec, owner, answering the audit's question 1.* Consequence: Latin typography,
left-to-right layout, and the shipped identity's fonts stay as they are. An Arabic
channel is a second identity and a second channel file, not a change to this one.

## Spending

**None, ever.** Local and manual only. Any tool whose useful tier is paid is out,
and no API key with a bill attached is wired in. *31 Dec, owner, answering the
audit's question 2; consistent with the standing instruction not to spend.*
Consequence: the cognitive stages stay prompt generators until a local model can
run them, and the video path is built from what runs on a CPU.

## Human gates

**Three: claims, script, final video.** Nothing publishes without the owner's
approval at each. *31 Dec, owner, answering the audit's question 3.* Consequence:
artifacts need an approval state, which they do not have yet; that is a prerequisite
for any publishing work rather than a detail of it.

## Scope of "reproduced"

**Computational results only, in mathematics and computer science.** *31 Dec, owner,
answering the audit's question 4.* Consequence: the reproduction record can demand
code, environment, seed and output, because those exist for this class of claim. A
claim that is not computational can be `established` or `inferred`, and cannot be
`reproduced`.

## Monetisation and licences

**The channel will be monetised**, so non-commercial licences are excluded
everywhere: engines, models, fonts and any asset brought into an episode. *31 Dec,
owner, answering the audit's question 5.* Consequence: XTTS-v2, F5-TTS and any
other non-commercial weights are out; `engines.allow_noncommercial` stays false; a
font or asset without a commercial-use licence does not ship.

## Engines

**SeeCode and Anima are the adopted pair. Anatomy is free on Anima's engine.
Teardown and Factory are optional and excluded. Tinycharts is out on its licence.**
*31 Dec, owner, answering the audit's question 6; SeeCode and Anima were already
installed and rendered for real on 30 December.* Consequence: the default engine
list should be narrowed to what is adopted and what actually draws the scene, which
is also the fix for a placeholder or a title-only engine reaching a final video.

## Visual identity

**The owner's channel identity stays out of this repository.** His channel is a
near-black ground with one teal accent; this repository ships its own light paper
identity (`#F4F1EA` ground, `#C2452D` accent) so that the framework is not his
channel and his channel is not published with the framework. *31 Dec, owner,
answering the audit's question 7.* Consequence: his palette and fonts live in his
private channel file, and the example channel must remain visibly different from
his channel.

## Hardware

**His machine is a Dell Precision 7560: 32 GB RAM, an NVIDIA T1200 mobile GPU with
4 GB of video memory, plus integrated Intel.** *31 Dec, owner, answering the
audit's question 8.* The honest consequence, recorded because it is the part that
matters: 4 GB is enough to accelerate forced alignment and to run a small local
model, and not enough to train anything or to run a substantial one. That GPU is
on his laptop and not in any sandbox this project runs in, so **nothing in the
pipeline may assume a GPU is present.** The build stays CPU-first: no GPU
requirement, no CUDA dependency, and no default path that needs hardware we cannot
see. A GPU path, if it is ever worth adding, is an optional accelerator behind a
flag and documented as untested here.

## Publishing

**YouTube is the destination and manual upload is acceptable.** The owner will
upload by hand if the integration is not worth building. *30 Dec, owner, in a voice
note.* Consequence: publishing is the last phase and gets the minimum that
satisfies the directive — an API client that would work, exercised against a local
fake, with the authorisation step named and never taken.

## Motion quality

**A scene may hold one frame for at most 2.5 s, and no more than 25% of its frames
may be identical to the frame before.** Both limits, and exceeding either one is a
defect rather than a note. *30 Dec, owner.* Consequence: the pacing gate in
`motion.pacing`, and the rule that a scene is fixed by adding motion, never by
cutting narration or shortening the scene.
