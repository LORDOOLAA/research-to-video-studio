"""A mark that summarises a body must differ from that body in tone."""
from __future__ import annotations

import unittest

from r2v.adapters.act import (ActError, build_act_page, contrast_ratio, mark_contrast,
                               source_hash)
from r2v.core.config import DEFAULTS
from r2v.core.util import read_json

RED = "#C2452D"
INK = "#1B1B19"


def _act(mark_colour: str, *, edge: bool = True) -> dict:
    """One cell with a line tracing either its top edge or its middle."""
    y = 100.0 if edge else 135.0
    act = {
        "id": "a", "duration_s": 4.0,
        "scenes": [{"id": "s01", "start_s": 0.0, "end_s": 4.0}],
        "camera": [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
        "objects": [
            {"id": "cell", "type": "rect", "x": 100.0, "y": 100.0, "w": 70.0, "h": 70.0,
             "fill": RED, "born": 0.0, "source": "cell"},
            {"id": "trace", "type": "line", "x1": 100.0, "y1": y, "x2": 170.0, "y2": y,
             "stroke": mark_colour, "width": 5, "born": 0.0,
             "source": "trace"},
        ],
    }
    for obj in act["objects"]:
        obj["source_sha256"] = source_hash(obj["source"])
    return act


class MarkContrastTests(unittest.TestCase):
    def test_the_same_tone_is_a_ratio_of_one(self):
        self.assertEqual(contrast_ratio(RED, RED), 1.0)

    def test_ink_on_red_clears_the_threshold(self):
        self.assertGreater(contrast_ratio(INK, RED), 3.0)

    def test_a_mark_in_the_body_tone_is_refused(self):
        problems = mark_contrast(_act(RED))
        self.assertEqual(len(problems), 1)
        self.assertIn("trace", problems[0])
        self.assertIn("1.00:1", problems[0])

    def test_a_mark_in_ink_passes(self):
        self.assertEqual(mark_contrast(_act(INK)), [])

    def test_a_mark_sharing_an_edge_with_the_body_still_counts(self):
        """The failure this check exists for rode exactly on the cell tops."""
        problems = mark_contrast(_act(RED, edge=True))
        self.assertEqual(len(problems), 1)

    def test_a_mark_away_from_every_body_is_not_measured(self):
        act = _act(RED)
        act["objects"][1].update({"x1": 400.0, "y1": 400.0, "x2": 470.0, "y2": 400.0})
        self.assertEqual(mark_contrast(act), [])

    def test_the_build_refuses_an_invisible_mark(self):
        identity = DEFAULTS["identity"]
        with self.assertRaises(ActError) as caught:
            build_act_page(_act(RED), identity, 1920, 1080)
        self.assertIn("cannot be told from what they mark", str(caught.exception))

    def test_the_build_accepts_a_visible_mark(self):
        page, facts = build_act_page(_act(INK), DEFAULTS["identity"], 1920, 1080)
        self.assertEqual(facts["objects"], 2)
        self.assertIn("trace", page)

    def test_the_shipped_learning_act_passes(self):
        from r2v.spec.build import expand, load
        act = expand(load("specs/learning-world.spec.json"),
                     load("examples/learning-world/narration-timed.json"))
        self.assertEqual(mark_contrast(act), [])


if __name__ == "__main__":
    unittest.main()


class StrokeTests(unittest.TestCase):
    """A stroked circle is a ring: the checker accepts it, so the page must draw it."""

    def test_a_stroked_circle_is_emitted_with_its_stroke(self):
        from r2v.adapters.act import build_act_page, source_hash
        from r2v.core.config import DEFAULTS

        def obj(**kw):
            kw["source"] = kw["id"]
            kw["source_sha256"] = source_hash(kw["source"])
            return kw

        act = {"id": "ring", "duration_s": 2.0, "world": {"width": 400, "height": 300},
               "palette": {"ground": "#000000"},
               "scenes": [{"id": "s1", "start_s": 0.0, "end_s": 2.0, "frames": 60}],
               "camera": [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
               "narration": {"scenes": []},
               "objects": [obj(id="ring", type="circle", x=0, y=0, r=20, fill="none",
                               stroke="#C8761E", **{"stroke-width": 6})]}
        page, _ = build_act_page(act, DEFAULTS["identity"], 400, 300)
        self.assertIn('stroke="#C8761E"', page)
        self.assertIn('fill="none"', page)
        self.assertIn('stroke-width="6.0"', page)
