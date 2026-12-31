"""Measure expansion with the shipped interpolator and with the one it replaced.

A grid scene pays for its data once per object if the interpolator walks the whole scope:
every object substituted every name in scope, so a spec whose data is as long as its object
count - C01's 97 by 97 weights - cost one string replacement per datum per object. The
shipped code fills only the placeholders a template names.

This tool exists so the numbers in the docs can be reproduced rather than believed. The
previous implementation is carried here, verbatim, because it is no longer in the tree.

    python3 tools/measure_expand.py --side 97
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import r2v.spec.build as build  # noqa: E402

NARRATION = {"scenes": [{"id": "c01", "text": "one", "speech_s": 2.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 2.0}]}]}


def previous_interpolate(text: str, context: dict) -> str:
    """The interpolator this replaced: every name in scope, substituted every time."""
    out = str(text)
    for key, value in context.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def grid_spec(side: int) -> dict:
    values = [((row * side + column) % side) / max(1, side - 1)
              for row in range(side) for column in range(side)]
    return {"spec_version": 2, "id": "measure", "data": {"w": values},
            "provenance": {"w": {"class": "synthetic", "locator": "measure"}},
            "ramps": {"weight": ["#101318", "#E8A33D"]},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"cells": {"over": "w", "as": "k"}},
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": [{"id": "cell_{k}", "kind": "rect", "in": "cells",
                         "x": f"-288 + (k - k % {side}) / {side} * 6 + (k % {side}) * 6",
                         "y": f"-288 + ((k - k % {side}) / {side}) * 6",
                         "w": 5, "h": 5, "rx": 1,
                         "fill": {"ramp": "weight", "of": "k_value", "domain": [0.0, 1.0]},
                         "source": "cell {k} of the weight"}]}


def measure(side: int) -> dict:
    spec = grid_spec(side)
    shipped = build._interpolate
    started = time.monotonic()
    act = build.expand(spec, NARRATION)
    now = time.monotonic() - started
    build._interpolate = previous_interpolate
    try:
        started = time.monotonic()
        build.expand(spec, NARRATION)
        before = time.monotonic() - started
    finally:
        build._interpolate = shipped
    return {"objects": len(act["objects"]), "now_s": round(now, 2), "before_s": round(before, 2)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--side", type=int, default=97, help="cells per side (default 97)")
    args = parser.parse_args()
    found = measure(args.side)
    print(f"{found['objects']} objects, data as long as the object count")
    print(f"  shipped interpolator: {found['now_s']} s")
    print(f"  previous one:         {found['before_s']} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
