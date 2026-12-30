# Quick start

This walks through the smallest complete run. It uses the demo episode, whose
numbers are computed rather than typed, and the `silent` voice provider, so it
needs nothing but Python and ffmpeg.

## 1. Build the demo's artifacts

```bash
cd examples/birthday-problem
python3 build_demo.py
```

That writes `analysis.json`, `claims.json`, `script.json` and `storyboard.json`
next to the script, computing every number in exact arithmetic.

## 2. Create a project and submit the artifacts

```bash
r2v init ../birthday-run --title "23 people, even odds"
cd ../birthday-run

r2v curriculum import ../birthday-problem/curriculum.json
r2v stage submit research   ../birthday-problem/analysis.json
r2v stage submit verify     ../birthday-problem/claims.json
r2v stage submit story      ../birthday-problem/script.json
r2v stage submit storyboard ../birthday-problem/storyboard.json
```

Each submission is validated against its schema. An invalid artifact is refused
with the exact path that failed, and nothing is stored.

## 3. Place it in the curriculum

```bash
r2v place --concepts probability,counting_pairs,independence,birthday_problem \
          --paper-id demo:birthday-problem
```

A concept whose prerequisites no finished episode teaches is `blocked`, and the
command exits non-zero. That is the curriculum doing its job.

## 4. Choose engines and check the scenes

```bash
r2v scenes build
```

For every scene you get the chosen engine, its score, and the engines that
refused with their reasons.

## 5. Narrate, render, assemble, check

```bash
r2v narrate                 # silent provider: correctly timed silence
r2v render                  # renders each scene and composites the ground
r2v assemble                # master.mp4 and subtitles.srt
r2v qa                      # the report, with numbers
```

`r2v qa` exits non-zero on a failure. Read the report at
`artifacts/qa-report.json`; `verdict: pass_with_skips` means a check could not
run, and the report says which and why.

## 6. Prepare the publishing kit

```bash
r2v publish-prep
```

It writes `media/publish/` with the master, captions, metadata and credits, and
uploads nothing. Uploading is a person's action, with their own credentials.

## Where things are

```
<project>/.r2v/          state, prompt packets, logs, render work directories
<project>/artifacts/     one JSON file per stage, validated
<project>/media/         narration, clips, master, publishing kit
```

Inspect at any time with `r2v status` and `r2v stage list`.
