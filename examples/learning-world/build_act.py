"""Build the learning-world act: a table that fills, and a curve drawn from the filling.

The point of the act is that the table and the curve are one object with one history.
The curve is not a chart beside a table; each of its points is plotted from the number
of cells that are lit at that step, so the moment the curve crosses is the moment a
particular set of cells lights up.

The numbers here are synthetic and labelled as such: this is the engine's proof of the
model, not an episode's data. A real act reads the same structure from a training log.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "src"))
from r2v.adapters.act import source_hash  # noqa: E402

STEPS = 40
CELLS = 144          # 12 x 12
DURATION = 42.0
FIRST_STEP_S = 3.0
LAST_STEP_S = 36.0
INK, DIM, ACCENT = "#1B1B19", "#6B6459", "#C2452D"
GROUND = "#F4F1EA"
WORLD_W, WORLD_H = 2400, 1500


def accuracy(step: int) -> float:
    """Synthetic: a plateau, a takeoff, a plateau. Mirrors how memorisation looks."""
    x = step / STEPS
    return 0.5 + 0.49 / (1.0 + math.exp(-(x - 0.55) * 14.0))


def build() -> dict:
    objects: list[dict] = []
    grid_x, grid_y = 210.0, 380.0
    cell, gap = 62.0, 11.0
    curve_x, curve_y = 1420.0, 1240.0
    curve_w, curve_h = 820.0, 760.0

    # the table exists before it means anything: every cell is born at the start, dark
    for row in range(12):
        for col in range(12):
            # Filled top-left first: the table reads like a page being written on,
            # which is what "cells filling in" means to a viewer.
            index = row * 12 + col
            x = grid_x + col * (cell + gap)
            y = grid_y + (11 - row) * (cell + gap)
            lit_at = None
            for step in range(STEPS):
                if round(accuracy(step) * CELLS) > index:
                    lit_at = step
                    break
            # lit_at 0 is a real step, not a missing one: `lit_at or STEPS` turned
            # every cell that lights at the start into a cell that lights at the end.
            step_index = STEPS if lit_at is None else lit_at
            born = FIRST_STEP_S + step_index * (LAST_STEP_S - FIRST_STEP_S) / STEPS
            source = f"cell {row},{col}"
            entry = {"id": f"cell_{row}_{col}", "type": "rect", "x": x, "y": y,
                     "w": cell, "h": cell, "rx": 6, "fill": GROUND, "born": 0.2,
                     "source": source, "source_sha256": source_hash(source)}
            if lit_at is not None:
                # the cell lights when its step arrives: a property change, not a new object
                entry.update({"from_fill": GROUND, "to_fill": ACCENT,
                              "from_at": round(born - 0.35, 2), "to_at": round(born, 2)})
            objects.append(entry)

    # the grid's frame, so the table reads as one object rather than as loose squares
    source = "table frame"
    objects.append({"id": "frame", "type": "rect", "x": grid_x - 26, "y": grid_y - 26,
                    "w": 12 * (cell + gap) + 44, "h": 12 * (cell + gap) + 44, "rx": 14,
                    "fill": "none", "born": 0.0, "source": source,
                    "source_sha256": source_hash(source)})

    # the curve: one point per step, each plotted from the lit count at that step
    points = []
    for step in range(STEPS):
        when = FIRST_STEP_S + step * (LAST_STEP_S - FIRST_STEP_S) / STEPS
        lit = round(accuracy(step) * CELLS)
        x = curve_x + curve_w * step / (STEPS - 1)
        y = curve_y - curve_h * (lit / CELLS)
        points.append((x, y, when, lit))
        source = f"curve point {step} (lit {lit})"
        objects.append({"id": f"pt_{step}", "type": "circle", "x": round(x, 1), "y": round(y, 1),
                        "r": 7, "fill": ACCENT, "born": round(when, 2),
                        "source": source, "source_sha256": source_hash(source)})
        if step:
            source = f"curve segment {step}"
            objects.append({"id": f"seg_{step}", "type": "line", "x1": round(points[step - 1][0], 1),
                            "y1": round(points[step - 1][1], 1), "x2": round(x, 1),
                            "y2": round(y, 1), "stroke": ACCENT, "width": 3, "opacity": 0.9,
                            "born": round(when, 2), "source": source,
                            "source_sha256": source_hash(source)})

    # the count, in screen space, one label per step so each is a fact at its own moment
    for step in range(0, STEPS, 4):
        when = FIRST_STEP_S + step * (LAST_STEP_S - FIRST_STEP_S) / STEPS
        lit = round(accuracy(step) * CELLS)
        nxt = FIRST_STEP_S + (step + 4) * (LAST_STEP_S - FIRST_STEP_S) / STEPS
        source = f"counter {lit} of {CELLS}"
        objects.append({"id": f"count_{step}", "type": "text", "x": 1320, "y": 1160,
                        "size": 74, "fill": INK, "weight": "600", "text": str(lit),
                        "space": "screen", "born": round(when, 2), "dies": round(nxt, 2),
                        "source": source, "source_sha256": source_hash(source)})
        source = f"counter unit at {step}"
        objects.append({"id": f"unit_{step}", "type": "text", "x": 1560, "y": 1145,
                        "size": 34, "fill": DIM, "text": f"of {CELLS} cells lit",
                        "space": "screen", "born": round(when, 2), "dies": round(nxt, 2),
                        "source": source, "source_sha256": source_hash(source)})

    source = "axis label"
    objects.append({"id": "axis", "type": "text", "x": curve_x, "y": curve_y + 70,
                    "size": 30, "fill": DIM, "text": "training step", "born": 1.0,
                    "source": source, "source_sha256": source_hash(source)})
    source = "threshold rule"
    objects.append({"id": "threshold", "type": "line", "x1": curve_x, "y1": curve_y - curve_h * 0.95,
                    "x2": curve_x + curve_w, "y2": curve_y - curve_h * 0.95,
                    "stroke": DIM, "width": 2, "opacity": 0.5, "born": 1.2,
                    "source": source, "source_sha256": source_hash(source)})

    narration = {"scenes": [
        {"id": "a01", "duration_s": 14.0,
         "text": "the table starts almost empty and the network starts almost guessing"},
        {"id": "a02", "duration_s": 14.0,
         "text": "then the cells begin to fill and the curve follows the cells"},
        {"id": "a03", "duration_s": 14.0,
         "text": "at the crossing the curve is not a line that happened it is these cells lit"},
    ]}
    act = {
        "id": "learning-world",
        "duration_s": DURATION,
        "world": {"width": WORLD_W, "height": WORLD_H},
        "synthetic_data": True,
        "scenes": [{"id": "a01", "start_s": 0.0, "end_s": 14.0, "idea": "the table starts empty"},
                   {"id": "a02", "start_s": 14.0, "end_s": 28.0, "idea": "the cells fill"},
                   {"id": "a03", "start_s": 28.0, "end_s": 42.0, "idea": "the crossing is cells"}],
        "camera": [{"t": 0.0, "x": WORLD_W * 0.42, "y": WORLD_H * 0.52, "zoom": 1.0},
                   {"t_word": "crossing", "scene": "a03", "x": WORLD_W * 0.46,
                    "y": WORLD_H * 0.50, "zoom": 1.06},
                   {"t": DURATION, "x": WORLD_W * 0.46, "y": WORLD_H * 0.50, "zoom": 1.06}],
        "narration": narration,
        "objects": objects,
    }
    return act


if __name__ == "__main__":
    act = build()
    out = pathlib.Path(__file__).with_name("act-learning.json")
    out.write_text(json.dumps(act, indent=1) + "\n")
    print(f"{len(act['objects'])} objects -> {out}")
