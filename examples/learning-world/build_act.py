"""The learning-world act: the lit frontier of a table IS the accuracy curve.

There is no chart beside the table. The table's cells fill column by column, and
because each column fills to a height taken from the accuracy at that step, the top
edge of the lit region is the accuracy curve. Trace that edge and you have the curve
without drawing it twice.

Then the table resolves: the cells fade, the traced edge thickens and grows into the
curve it already was, and the camera pulls back so the curve owns the frame. Same
objects, one transformation, nothing appears and nothing is discarded.

Numbers are synthetic and labelled as such: this is the engine's proof of the model,
not an episode's data. A real act reads the same structure from a training log.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from r2v.adapters.act import source_hash  # noqa: E402

COLS, ROWS = 14, 12
DURATION = 42.0
FILL_FROM, FILL_TO = 2.5, 26.0     # the table fills across these seconds
RESOLVE_AT = 30.0                   # cells fade, the frontier becomes the curve
INK, DIM, ACCENT, GROUND = "#1B1B19", "#6B6459", "#C2452D", "#F4F1EA"
WORLD_W, WORLD_H = 2400, 1500
GRID_X, GRID_BOTTOM = 300.0, 1240.0
CELL, GAP = 70.0, 12.0


def accuracy(x: float) -> float:
    """Synthetic learning curve: plateau, takeoff, plateau."""
    return 0.5 + 0.49 / (1.0 + math.exp(-(x - 0.55) * 12.0))


def build() -> dict:
    objects: list[dict] = []
    heights = []
    for col in range(COLS):
        fraction = col / (COLS - 1)
        lit = max(0, min(ROWS, round(accuracy(fraction) * ROWS)))
        heights.append(lit)
        when = FILL_FROM + fraction * (FILL_TO - FILL_FROM)
        for row in range(lit):
            x = GRID_X + col * (CELL + GAP)
            y = GRID_BOTTOM - (row + 1) * (CELL + GAP)
            source = f"cell {col},{row}"
            objects.append({
                "id": f"cell_{col}_{row}", "type": "rect", "x": x, "y": y,
                "w": CELL, "h": CELL, "rx": 6, "fill": ACCENT, "born": round(when, 2),
                "source": source, "source_sha256": source_hash(source)})

    # the frontier: the top of each column's lit stack, traced as it advances
    tops = []
    for col in range(COLS):
        x = GRID_X + col * (CELL + GAP) + CELL / 2
        # the traced edge rides just above the cells it summarises, in ink rather
        # than accent: a red line on a red table is not a trajectory, it is a seam
        y = GRID_BOTTOM - heights[col] * (CELL + GAP) - 12
        tops.append((x, y))
        when = FILL_FROM + (col / (COLS - 1)) * (FILL_TO - FILL_FROM)
        source = f"frontier point {col}"
        objects.append({"id": f"fp_{col}", "type": "circle", "x": round(x, 1), "y": round(y, 1),
                        "r": 9, "fill": INK, "born": round(when, 2),
                        # the resolve: the frontier's samples grow into the curve's dots
                        "from_r": 9, "to_r": 19, "from_at": RESOLVE_AT, "to_at": RESOLVE_AT + 4.0,
                        "source": source, "source_sha256": source_hash(source)})
        if col:
            source = f"frontier segment {col}"
            objects.append({"id": f"fs_{col}", "type": "line",
                            "x1": round(tops[col - 1][0], 1), "y1": round(tops[col - 1][1], 1),
                            "x2": round(x, 1), "y2": round(y, 1), "stroke": INK,
                            "width": 5, "opacity": 0.9, "born": round(when, 2),
                            "from_width": 5, "to_width": 9,
                            "from_at": RESOLVE_AT, "to_at": RESOLVE_AT + 4.0,
                            "source": source, "source_sha256": source_hash(source)})

    # the count, in screen space: one label per bucket, and the last one lives to the end.
    # It counts the cells that are lit at that moment, not the cells the curve will
    # eventually imply: a counter that runs ahead of the picture is a lie the viewer
    # can check by counting rows.
    def lit_so_far(fraction: float) -> int:
        when = FILL_FROM + fraction * (FILL_TO - FILL_FROM)
        total = 0
        for col in range(COLS):
            col_when = FILL_FROM + (col / (COLS - 1)) * (FILL_TO - FILL_FROM)
            if col_when <= when + 1e-6:
                total += heights[col]
        return total

    # the last bucket is the end state, and it must show the real total
    buckets = list(range(0, COLS, 2)) + [COLS - 1]
    for index in buckets:
        fraction = index / (COLS - 1)
        lit = lit_so_far(fraction)
        when = FILL_FROM + fraction * (FILL_TO - FILL_FROM)
        nxt = (FILL_FROM + min(1.0, (index + 2) / (COLS - 1)) * (FILL_TO - FILL_FROM))
        dies = DURATION if index >= COLS - 2 else round(nxt, 2)
        source = f"counter {lit} of {ROWS * COLS}"
        objects.append({"id": f"count_{index}", "type": "text", "x": 1450, "y": 1000,
                        "size": 76, "fill": INK, "weight": "600", "text": str(lit),
                        "space": "screen", "born": round(when, 2), "dies": dies,
                        "source": source, "source_sha256": source_hash(source)})
        source = f"counter unit {index}"
        objects.append({"id": f"unit_{index}", "type": "text", "x": 1680, "y": 988,
                        "size": 28, "fill": DIM, "text": "cells lit",
                        "space": "screen", "born": round(when, 2), "dies": dies,
                        "source": source, "source_sha256": source_hash(source)})

    narration = {"scenes": [
        {"id": "a01", "duration_s": 14.0,
         "text": "half the table is lit before training even starts and nothing has been learned"},
        {"id": "a02", "duration_s": 14.0,
         "text": "then the frontier moves and the edge of the lit region is the curve"},
        {"id": "a03", "duration_s": 14.0,
         "text": "at the crossing the curve is the shape of the frontier not a line beside it"},
    ]}
    return {
        "id": "learning-world", "duration_s": DURATION,
        "world": {"width": WORLD_W, "height": WORLD_H}, "synthetic_data": True,
        "scenes": [{"id": "a01", "start_s": 0.0, "end_s": 14.0, "idea": "the plateau"},
                   {"id": "a02", "start_s": 14.0, "end_s": 28.0, "idea": "the frontier moves"},
                   {"id": "a03", "start_s": 28.0, "end_s": 42.0, "idea": "the curve is the edge"}],
        "camera": [
            {"t": 0.0, "x": 1150, "y": 780, "zoom": 0.86},
            {"t": FILL_TO, "x": 1180, "y": 760, "zoom": 0.86},
            {"t_word": "crossing", "scene": "a03", "x": 1180, "y": 760, "zoom": 0.88},
            # once the table has resolved, the curve is the subject: the camera
            # moves in so the frame is the curve rather than a line in a field
            # a gentle push, not a crop: the table stays whole and the frontier
            # reads on it, and the counter keeps the empty margin it sits in
            {"t": RESOLVE_AT + 4.0, "x": 1170, "y": 760, "zoom": 0.87},
            {"t": DURATION, "x": 1170, "y": 760, "zoom": 0.86}],
        "narration": narration,
        "objects": objects,
    }


if __name__ == "__main__":
    act = build()
    out = pathlib.Path(__file__).with_name("act-learning.json")
    out.write_text(json.dumps(act, indent=1) + "\n")
    print(f"{len(act['objects'])} objects -> {out}")
