"""A binding into a pair: one row of two numbers, two scalars.

The embedding scenes are a scatter of ninety-seven points whose x and y come from one
two-number row. The shape binds scalars, so the row is split into two names by the
collection rather than reached for with an index at every use - and where it cannot be
split, the build says which member and why.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.spec.build import SpecError, evaluate, expand

NARRATION = {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}
EMBEDDING = [[0.3, -1.2], [1.1, 0.4], [-0.7, 2.0]]


def _spec(embedding=None, collection=None, objects=None) -> dict:
    return {"spec_version": 2, "id": "scatter",
            "data": {"embedding": embedding if embedding is not None else EMBEDDING},
            "provenance": {"embedding": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"points": collection or {"over": "embedding", "as": "p",
                                                     "as_pair": ["px", "py"]}},
            "camera": [{"t": 0, "x": 600, "y": 300, "zoom": 1}],
            "objects": objects or [
                {"id": "dot_{p}", "kind": "circle", "in": "points",
                 "x": "600 + px * 100", "y": "300 + py * 100", "r": 4,
                 "fill": "#C8CDD2", "source": "point {p}"}]}


class PairBindingTests(unittest.TestCase):
    def test_each_member_gives_two_numbers(self):
        act = expand(_spec(), NARRATION)
        placed = [(obj["x"], obj["y"]) for obj in act["objects"]]
        self.assertEqual(placed, [(630.0, 180.0), (710.0, 340.0), (530.0, 500.0)])

    def test_an_index_still_works_without_a_pair(self):
        spec = _spec(collection={"over": "embedding", "as": "p"},
                     objects=[{"id": "dot_{p}", "kind": "circle", "in": "points",
                               "x": "600 + p_value[0] * 100", "y": "300 + p_value[1] * 100",
                               "r": 4, "fill": "#C8CDD2", "source": "point {p}"}])
        act = expand(spec, NARRATION)
        self.assertEqual([(obj["x"], obj["y"]) for obj in act["objects"]],
                         [(630.0, 180.0), (710.0, 340.0), (530.0, 500.0)])


class PairRefusalTests(unittest.TestCase):
    def test_a_member_that_is_not_a_pair_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec(embedding=[0.3, 1.1]), NARRATION)
        message = str(caught.exception)
        self.assertIn("as_pair", message)
        self.assertIn("Member 0", message)

    def test_a_pair_that_is_not_two_numbers_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec(embedding=[[0.3, "x"]]), NARRATION)
        self.assertIn("not a number", str(caught.exception))

    def test_as_pair_needs_exactly_two_names(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec(collection={"over": "embedding", "as": "p", "as_pair": ["px"]}),
                   NARRATION)
        self.assertIn("two names", str(caught.exception))

    def test_an_index_that_is_not_there_refuses_and_names_it(self):
        with self.assertRaises(SpecError) as caught:
            evaluate("row[2]", {"row": [1, 2]})
        message = str(caught.exception)
        self.assertIn("row[2]", message)
        self.assertIn("no such element", message)


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class ScatterTests(unittest.TestCase):
    """The dots land where the pairs say, measured on the frame."""

    def test_each_dot_lands_at_its_pair(self):
        from r2v.adapters.act import build_act_page, source_hash
        from r2v.adapters.capture import capture_page
        from r2v.core.config import DEFAULTS

        act = expand(_spec(), NARRATION)
        for obj in act["objects"]:
            obj["source_sha256"] = source_hash(obj["source"])
        page, _ = build_act_page(act, DEFAULTS["identity"], 1200, 900)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=1, fps=30, width=1200, height=900,
                     alpha=False, seek=True, start=0, ground="#000000")
        found = _ink(work / "f" / "frame_00000.png", 1200, 900)
        # the camera sits at (600, 300) with zoom 1 on a 1200 by 900 frame, so a world
        # point lands at (600 + x - 600, 450 + y - 300)
        for x, y in ((630, 330), (710, 490), (530, 650)):
            if not (0 <= x < 1200 and 0 <= y < 900):
                continue
            self.assertTrue(any(abs(fx - x) <= 6 and abs(fy - y) <= 6 for fx, fy in found),
                            f"no dot near screen ({x}, {y})")


def _ink(path, width, height, colour=(200, 205, 210), delta=20):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    points = []
    for y in range(height):
        row = y * width * 3
        for x in range(width):
            index = row + x * 3
            if abs(raw[index] - colour[0]) <= delta and abs(raw[index + 1] - colour[1]) <= delta \
                    and abs(raw[index + 2] - colour[2]) <= delta:
                points.append((x, y))
    if not points:
        raise AssertionError(f"no ink in {path}")
    return points
