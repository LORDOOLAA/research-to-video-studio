"""A crossing: the first place a series passes a threshold, and the point it passes at.

B04 draws a curve crossing a threshold with the crossing marked. The form gives the index
where it happens - "four thousand five hundred steps" - and the point as x and y, so a
circle or a line sits on the curve rather than on the sample after it.

The refusal that matters is a series that never crosses: it names the furthest the series
reached, because a mark at the end of the curve would say it crossed when it did not.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.adapters.act import build_act_page, source_hash
from r2v.adapters.capture import capture_page
from r2v.core.config import DEFAULTS
from r2v.spec.build import SpecError, crossing_of, expand

NARRATION = {"scenes": [{"id": "b04", "text": "one", "speech_s": 2.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 2.0}]}]}
RISING = [[0, 0.0], [1, 0.2], [2, 0.4], [3, 0.6], [4, 0.8]]
FALLING = [[0, 0.8], [1, 0.6], [2, 0.4], [3, 0.2], [4, 0.0]]


def _spec(curve=None, threshold="thresholds[0]", direction=None, field=None,
          extra=None) -> dict:
    declaration = {"crossing": "curve_line", "threshold": threshold}
    if direction:
        declaration["direction"] = direction
    if field:
        declaration["field"] = field
    objects = [
        {"id": "curve_line", "kind": "polyline", "in": "points",
         "x": "curve[position][0]", "y": "curve[position][1]",
         "stroke": "#C8CDD2", "width": 2, "fill": "none", "source": "the curve"},
        {"id": "mark", "kind": "circle", "r": 7, "fill": "#E8A33D", "source": "the mark",
         "x": dict(declaration), "y": dict(declaration, field="y")},
    ]
    if extra:
        objects.append(extra)
    return {"spec_version": 2, "id": "crossing",
            "data": {"curve": curve if curve is not None else RISING, "thresholds": [0.5]},
            "provenance": {"curve": {"class": "synthetic", "locator": "t"},
                           "thresholds": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"points": {"over": "curve", "as": "position"}},
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": objects}


def _act(**kw):
    act = expand(_spec(**kw), NARRATION)
    for obj in act["objects"]:
        obj["source_sha256"] = source_hash(obj["source"])
    return act


class ACrossingIsAPointTests(unittest.TestCase):
    def test_the_index_and_the_point_are_both_given(self):
        found = crossing_of([[0, 0.0], [1, 0.4], [2, 0.6], [3, 0.9]], 0.5, "above")
        self.assertEqual(found["index"], 2)
        self.assertAlmostEqual(found["x"], 1.5)
        self.assertAlmostEqual(found["y"], 0.5)

    def test_a_falling_series_crosses_going_below(self):
        found = crossing_of([[0, 0.9], [1, 0.6], [2, 0.4]], 0.5, "below")
        self.assertEqual(found["index"], 2)
        self.assertAlmostEqual(found["y"], 0.5)

    def test_a_series_that_never_crosses_has_no_crossing(self):
        self.assertIsNone(crossing_of([[0, 0.0], [1, 0.1]], 0.5, "above"))

    def test_the_mark_lands_where_the_curve_passes(self):
        act = _act()
        mark = [obj for obj in act["objects"] if obj["id"] == "mark"][0]
        self.assertAlmostEqual(mark["x"], 2.5)
        self.assertAlmostEqual(mark["y"], 0.5)

    def test_the_index_is_available_for_a_label(self):
        label = {"id": "steps", "kind": "text", "x": 0, "y": 0, "size": 40,
                 "fill": "#FFFFFF", "source": "the steps it took",
                 "text": {"crossing": "curve_line", "threshold": "thresholds[0]",
                          "field": "index"}}
        act = _act(extra=label)
        figure = [obj for obj in act["objects"] if obj["id"] == "steps"][0]
        self.assertEqual(figure["text"], 3)

    def test_what_crossed_where_is_carried_in_the_facts(self):
        act = _act()
        _, facts = build_act_page(act, DEFAULTS["identity"], 800, 400)
        self.assertEqual(facts["crossings"]["curve_line"]["index"], 3)

    def test_a_series_that_never_crosses_refuses_and_names_how_far_it_got(self):
        with self.assertRaises(SpecError) as caught:
            _act(curve=[[0, 0.0], [1, 0.2], [2, 0.4]])
        message = str(caught.exception)
        self.assertIn("never passes 0.5 going above", message)
        self.assertIn("0.4", message)
        self.assertIn("would say it crossed when it did not", message)

    def test_a_series_that_is_not_there_refuses(self):
        declaration = {"crossing": "nope", "threshold": "thresholds[0]"}
        spec = _spec()
        spec["objects"][1]["x"] = declaration
        with self.assertRaises(SpecError) as caught:
            expand(spec, NARRATION)
        self.assertIn("'nope' is not a series", str(caught.exception))

    def test_a_direction_that_is_not_a_direction_refuses(self):
        with self.assertRaises(SpecError) as caught:
            _act(direction="sideways")
        message = str(caught.exception)
        self.assertIn("sideways", message)
        self.assertIn("above, below", message)

    def test_a_field_that_is_not_part_of_a_crossing_refuses(self):
        with self.assertRaises(SpecError) as caught:
            _act(field="slope")
        message = str(caught.exception)
        self.assertIn("slope", message)
        self.assertIn("x, y, index", message)

    def test_a_threshold_that_is_not_a_number_refuses(self):
        with self.assertRaises(SpecError) as caught:
            _act(threshold="halfway")
        self.assertIn("threshold", str(caught.exception))

    def test_a_series_that_moves_refuses(self):
        spec = _spec()
        spec["objects"][0]["keys"] = {"points": [[0.0, [[0, 0], [1, 1]]]]}
        with self.assertRaises(SpecError) as caught:
            expand(spec, NARRATION)
        self.assertIn("moves", str(caught.exception))


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class ACrossingOnTheFrameTests(unittest.TestCase):
    def test_the_mark_is_drawn_on_the_curve_where_it_crosses(self):
        act = _act()
        # the curve is drawn in world coordinates and the mark sits on it; a camera at the
        # origin with zoom 1 puts world (2.5, 0.5) at screen (402.5, 200.5)
        page, _ = build_act_page(act, DEFAULTS["identity"], 800, 400)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=1, fps=30, width=800, height=400,
                     alpha=False, seek=True, start=0, ground="#000000")
        shot = sorted((work / "f").glob("frame_*.png"))[0]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(shot), "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        def ink(x, y):
            index = (y * 800 + x) * 3
            return all(abs(raw[index + channel] - target) <= 30
                       for channel, target in enumerate((232, 163, 61)))
        self.assertTrue(ink(402, 200), "no mark at the crossing point")
        self.assertFalse(ink(402, 320), "the mark is somewhere the curve is not")


if __name__ == "__main__":
    unittest.main()
