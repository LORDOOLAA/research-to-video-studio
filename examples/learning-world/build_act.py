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
from r2v.adapters.act import FADE_S, cue_onset, source_hash  # noqa: E402

COLS, ROWS = 14, 12
FPS = 30
LEAD = 0.4                          # silence before a scene's first word
# A cue is set to the moment the object is *seen* to arrive, which is half a fade
# after its born time. act.cue_onset computes that from FADE_S, so the compensation
# follows the fade instead of being a number typed here.
DWELL = {"a01": 1.32, "a02": 1.18, "a03": 1.40}   # after the last word of a scene
HERE = pathlib.Path(__file__).resolve().parent
INK, DIM, ACCENT, GROUND = "#1B1B19", "#6B6459", "#C2452D", "#F4F1EA"
WORLD_W, WORLD_H = 2400, 1500
GRID_X, GRID_BOTTOM = 300.0, 1240.0
CELL, GAP = 70.0, 12.0


def accuracy(x: float) -> float:
    """Synthetic learning curve: plateau, takeoff, plateau."""
    return 0.5 + 0.49 / (1.0 + math.exp(-(x - 0.55) * 12.0))


def timeline() -> dict:
    """Scene windows from the voice, quantised to whole frames.

    The act's length is what is spoken in it plus a dwell, not a number chosen before
    the narration existed: LEAD, the measured read, the dwell, rounded to frames so a
    cue resolves to a frame boundary rather than to a fraction of one.
    """
    timed = json.loads((HERE / "narration-timed.json").read_text())
    scenes, at = [], 0.0
    for segment in timed["scenes"]:
        speech = float(segment["speech_s"])
        frames = int(round((LEAD + speech + DWELL[segment["id"]]) * FPS))
        length = frames / FPS
        scenes.append({"id": segment["id"], "start_s": round(at, 4),
                       "end_s": round(at + length, 4), "frames": frames,
                       "lead_s": LEAD, "speech_s": speech,
                       "words": segment["words"], "text": segment["text"]})
        at += length
    return {"scenes": scenes, "duration_s": round(at, 4), "frames": int(round(at * FPS))}


def word_at(plan: dict, scene_id: str, word: str) -> float:
    """Absolute act time of a word, from the measured read rather than a guess."""
    for scene in plan["scenes"]:
        if scene["id"] != scene_id:
            continue
        for entry in scene["words"]:
            if entry["word"] == word:
                return round(scene["start_s"] + scene["lead_s"] + float(entry["start_s"]), 3)
    raise SystemExit(f"{word!r} is not spoken in {scene_id}")


def build() -> dict:
    plan = timeline()
    duration = plan["duration_s"]
    most_at = word_at(plan, "a01", "most")
    move_at = word_at(plan, "a02", "move")
    curve_at = word_at(plan, "a03", "curve")
    objects: list[dict] = []
    heights = []
    for col in range(COLS):
        fraction = col / (COLS - 1)
        lit = max(0, min(ROWS, round(accuracy(fraction) * ROWS)))
        heights.append(lit)
    # the plateau is every column that has not started climbing yet; it fills during
    # the first sentence and is still holding when the word "most" arrives, and the
    # climb begins on "move" rather than a beat before it.
    plateau = max(index for index, lit in enumerate(heights) if lit == heights[0])
    plateau_end = cue_onset(most_at) - 0.20      # the plateau is complete before "most"
    climb_from, climb_to = cue_onset(move_at), cue_onset(curve_at) - 0.25
    resolve_at = cue_onset(curve_at)

    def born_of(col: int) -> float:
        if col <= plateau:
            return round(0.30 + (col / max(1, plateau)) * (plateau_end - 0.30), 3)
        span = max(1, COLS - 1 - plateau)
        return round(climb_from + ((col - plateau - 1) / span) * (climb_to - climb_from), 3)

    for col in range(COLS):
        lit = heights[col]
        when = born_of(col)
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
        y = GRID_BOTTOM - heights[col] * (CELL + GAP)
        tops.append((x, y))
        when = born_of(col)
        source = f"frontier point {col}"
        objects.append({"id": f"fp_{col}", "type": "circle", "x": round(x, 1), "y": round(y, 1),
                        "r": 9, "fill": INK, "born": round(when, 2),
                        # the resolve: the frontier's samples grow into the curve's dots
                        "from_r": 9, "to_r": 19, "from_at": round(resolve_at, 3),
                        "to_at": round(min(duration, resolve_at + 1.2), 3),
                        "source": source, "source_sha256": source_hash(source)})
        if col:
            source = f"frontier segment {col}"
            objects.append({"id": f"fs_{col}", "type": "line",
                            "x1": round(tops[col - 1][0], 1), "y1": round(tops[col - 1][1], 1),
                            "x2": round(x, 1), "y2": round(y, 1), "stroke": INK,
                            "width": 5, "opacity": 0.9, "born": round(when, 2),
                            "from_width": 5, "to_width": 9,
                            "from_at": round(resolve_at, 3),
                            "to_at": round(min(duration, resolve_at + 1.2), 3),
                            "source": source, "source_sha256": source_hash(source)})

    # the count, in screen space: one label per bucket, and the last one lives to the end.
    # It counts the cells that are lit at that moment, not the cells the curve will
    # eventually imply: a counter that runs ahead of the picture is a lie the viewer
    # can check by counting rows.
    def lit_so_far(col: int) -> int:
        return sum(heights[:col + 1])

    # the last bucket is the end state, and it must show the real total
    # One bucket per column, not one per two: the counter must equal what is on
    # screen at every moment, and a bucket that skips a column shows 30 while 37
    # cells are lit - a lie the viewer can check by counting.
    buckets = list(range(COLS))
    for index in buckets:
        lit = lit_so_far(index)
        when = born_of(index)
        dies = round(duration, 3) if index >= COLS - 1 else round(born_of(index + 1), 3)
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

    # The narration carries the measured word times, so a camera cue keyed to a word
    # resolves to where the voice actually is rather than to an even spread.
    narration = {"scenes": [{"id": scene["id"], "text": scene["text"],
                             "words": scene["words"]} for scene in plan["scenes"]]}
    return {
        "id": "learning-world", "duration_s": duration,
        "world": {"width": WORLD_W, "height": WORLD_H}, "synthetic_data": True,
        "scenes": [{"id": scene["id"], "start_s": scene["start_s"], "end_s": scene["end_s"],
                    "idea": idea, "frames": scene["frames"]}
                   for scene, idea in zip(plan["scenes"], ("the plateau", "the frontier moves",
                                                           "the curve is the edge"))],
        "camera": [
            {"t": 0.0, "x": 1150, "y": 780, "zoom": 0.86},
            {"t": round(climb_from, 3), "x": 1180, "y": 760, "zoom": 0.86},
            {"t_word": "curve", "scene": "a03", "x": 1180, "y": 760, "zoom": 0.88},
            # once the table has resolved, the curve is the subject: the camera
            # moves in so the frame is the curve rather than a line in a field
            # a gentle push, not a crop: the table stays whole and the frontier
            # reads on it, and the counter keeps the empty margin it sits in
            {"t": round(min(duration, resolve_at + 1.2), 3), "x": 1170, "y": 760, "zoom": 0.87},
            {"t": duration, "x": 1170, "y": 760, "zoom": 0.86}],
        "narration": narration,
        "objects": objects,
    }


if __name__ == "__main__":
    act = build()
    out = pathlib.Path(__file__).with_name("act-learning.json")
    out.write_text(json.dumps(act, indent=1) + "\n")
    print(f"{len(act['objects'])} objects, {act['duration_s']:.3f}s "
          f"({int(round(act['duration_s'] * FPS))} frames) -> {out}")
