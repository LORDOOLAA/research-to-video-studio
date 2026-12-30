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
