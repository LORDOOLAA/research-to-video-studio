# Installation

## What you need

| Requirement | Why | Required? |
| --- | --- | --- |
| Python 3.10+ | the whole framework | yes |
| ffmpeg and ffprobe | anything that touches media | for rendering and QA |
| Node 20+ and Chrome/Chromium | the built-in `svg` engine and the capture step | for the SVG engine |
| Manim + LaTeX | mathematical animation | optional |
| SeeCode / Anima / Anatomy / Factory / Teardown | other visual engines | optional |
| a TTS binary or endpoint | real narration | optional (the `silent` provider needs nothing) |

There are no Python package dependencies. The core is the standard library.

## Install

```bash
git clone <this repository> research-to-video-studio
cd research-to-video-studio
python3 -m pip install -e .          # gives you the `r2v` command
```

Without installing, run it from the checkout:

```bash
PYTHONPATH=src python3 -m r2v doctor
```

## Check what you have

```bash
r2v doctor
```

Every engine reports `ok`, `absent` or `unusable` with a reason. `absent` means
install it; `unusable` means it is installed and something is wrong, and the
reason says what.

## Point the framework at an engine

Engines stay external; nothing is vendored. Give the adapter a path:

```bash
export R2V_SEECODE_ROOT=/path/to/SeeCode
export R2V_ANIMA_ROOT=/path/to/anima
export R2V_ANATOMY_ROOT=/path/to/anatomy
export R2V_FACTORY_ROOT=/path/to/factory-skill
export R2V_TEARDOWN_ROOT=/path/to/teardown
export R2V_CHROME=/usr/bin/google-chrome
```

## Reproduce the tests

```bash
python3 -m unittest discover -s tests -t .
```

Tests that need ffmpeg, Node or Chrome skip with a stated reason when those are
missing. See [testing.md](testing.md).
