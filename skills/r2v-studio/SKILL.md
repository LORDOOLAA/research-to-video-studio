---
name: r2v-studio
description: Run a research-to-video production with the r2v command line: discover and evaluate papers, place concepts in a curriculum, build a claims ledger, write a script and storyboard, choose visual engines per scene, render, narrate, assemble and run quality checks. Use when someone wants to turn a paper or a research area into an educational video, or to resume such a production.
license: MIT
---

# r2v-studio

The `r2v` command drives one episode through a fixed sequence of stages. Each stage
reads named artifacts and writes one; nothing happens off-disk.

## Before you start

```bash
r2v doctor          # which engines and voices are usable here, and why not
r2v stage list      # every stage, its artifact, and whether it is deterministic
```

A stage marked *deterministic* runs locally. A stage marked *agent fills* writes a
prompt packet and waits for you to submit JSON: `research`, `verify` and `story`.
**The framework does not read papers or write scripts for you.** If you are the
agent, those three stages are your work.

## The sequence

```bash
r2v init <dir> --title "<episode title>"
r2v --project <dir> discover "<query>" --limit 15
r2v --project <dir> evaluate scores.json          # every axis needs a written reason
r2v --project <dir> curriculum import graph.json
r2v --project <dir> place --concepts a,b,c --paper-id <id>
r2v --project <dir> stage prepare research        # writes the packet
r2v --project <dir> stage submit research analysis.json
r2v --project <dir> stage prepare verify
r2v --project <dir> stage submit verify claims.json
r2v --project <dir> stage prepare story
r2v --project <dir> stage submit story script.json
r2v --project <dir> storyboard build              # then edit and submit by hand
r2v --project <dir> scenes build                  # engine per scene, with reasons
r2v --project <dir> narrate [--provider command]
r2v --project <dir> render [--only s03,s04]
r2v --project <dir> assemble
r2v --project <dir> qa
r2v --project <dir> publish-prep
```

## Rules that are enforced, not advised

- A claim classed `reproduced` must name a reproduction that exists and has status
  `reproduced`. Presenting your own experiment as the paper's result is the failure
  the ledger exists to prevent.
- A scene whose required label is never drawn fails QA.
- A clip whose background does not match the channel ground fails QA.
- `publish-prep` refuses to build a kit for an episode that failed QA, and it never
  uploads anything.
- Skips are reported as skips. `pass_with_skips` is not `pass`.

## When a stage refuses

Read the refusal. `scenes build` prints why each engine declined a scene; a scene
with no engine means nothing here can render it and you should change the visual
kind or install an engine. `qa` prints one line per check with its number and limit.
