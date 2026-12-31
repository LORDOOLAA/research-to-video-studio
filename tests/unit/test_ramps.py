"""A colour scale: a datum through a declared ramp, not a hex code per cell.

C01 is 9,409 cells coloured by the magnitude of a weight. Keying a fill per cell works
and would be a generated file nobody can read; a ramp is a declaration a person can check.
The failures that would otherwise paint something plausible refuse: a ramp that is not
declared, a domain that is empty or inverted, a direction that is not a direction, and a
datum outside the domain - which refuses by name unless the spec says "outside": "clamp",
in which case the render reports how many it clamped.

Two things are measured rather than asserted: that low, middle and high data produce
three different fills in the order the ramp says, on rendered pixels, and that 9,409 cells
render in a time that does not make C01 impossible.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import time
import unittest

from r2v.adapters.act import build_act_page, source_hash
from r2v.adapters.capture import capture_page
from r2v.core.config import DEFAULTS
from r2v.spec.build import SpecError, expand, ramp_colour

NARRATION = {"scenes": [{"id": "c01", "text": "one", "speech_s": 2.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 2.0}]}]}
DARK, AMBER = "#101318", "#E8A33D"


def _spec(values=(0.0, 0.5, 1.0), fill=None, ramps=None, size=120) -> dict:
    fill = fill or {"ramp": "weight", "of": "k_value", "domain": [0.0, 1.0]}
    return {"spec_version": 2, "id": "ramp",
            "data": {"w": list(values)},
            "provenance": {"w": {"class": "synthetic", "locator": "t"}},
            "ramps": ramps if ramps is not None else {"weight": [DARK, AMBER]},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"cells": {"over": "w", "as": "k"}},
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": [{"id": "cell_{k}", "kind": "rect", "in": "cells",
                         "x": "-240 + k * 240", "y": -size // 2, "w": size, "h": size,
                         "fill": fill, "source": "cell {k} of the weight"}]}


def _act(**kw):
    act = expand(_spec(**kw), NARRATION)
    for obj in act["objects"]:
        obj["source_sha256"] = source_hash(obj["source"])
    return act


def _luminance(colour: str) -> float:
    return sum(int(colour[index:index + 2], 16) for index in (1, 3, 5))


class ARampIsAScaleTests(unittest.TestCase):
    def test_the_ends_of_the_ramp_are_the_ends_of_the_domain(self):
        self.assertEqual(ramp_colour([DARK, AMBER], 0.0), DARK)
        self.assertEqual(ramp_colour([DARK, AMBER], 1.0), AMBER)

    def test_the_middle_is_between_the_two(self):
        middle = _luminance(ramp_colour([DARK, AMBER], 0.5))
        self.assertGreater(middle, _luminance(DARK))
        self.assertLess(middle, _luminance(AMBER))

    def test_three_data_become_three_fills_in_the_order_the_ramp_says(self):
        act = _act()
        fills = [obj["fill"] for obj in act["objects"]]
        self.assertEqual(len(set(fills)), 3, f"the ramp painted two cells the same: {fills}")
        self.assertEqual(fills, sorted(fills, key=_luminance))

    def test_a_descending_ramp_runs_the_other_way(self):
        act = _act(fill={"ramp": "weight", "of": "k_value", "domain": [0.0, 1.0],
                         "direction": "descending"})
        fills = [obj["fill"] for obj in act["objects"]]
        self.assertEqual(fills, sorted(fills, key=_luminance, reverse=True))

    def test_a_datum_outside_the_domain_refuses_and_offers_the_two_ways_out(self):
        with self.assertRaises(SpecError) as caught:
            _act(values=(0.0, 0.5, 1.4))
        message = str(caught.exception)
        self.assertIn("1.4 is outside the domain", message)
        self.assertIn("clamp", message)

    def test_clamping_paints_the_end_and_says_how_many(self):
        act = _act(values=(0.0, 0.5, 1.4),
                   fill={"ramp": "weight", "of": "k_value", "domain": [0.0, 1.0],
                         "outside": "clamp"})
        self.assertEqual(act["objects"][2]["fill"], AMBER)
        self.assertEqual(act["ramp_clamped"], ["cell_2"])
        _, facts = build_act_page(act, DEFAULTS["identity"], 800, 400)
        self.assertEqual(facts["ramp_clamped"], ["cell_2"])

    def test_a_ramp_that_is_not_declared_refuses_and_lists_the_ones_that_are(self):
        with self.assertRaises(SpecError) as caught:
            _act(fill={"ramp": "heat", "of": "k_value", "domain": [0.0, 1.0]})
        message = str(caught.exception)
        self.assertIn("'heat' is not a declared ramp", message)
        self.assertIn("weight", message)

    def test_an_empty_or_inverted_domain_refuses(self):
        for domain in ([1.0, 1.0], [1.0, 0.0]):
            with self.assertRaises(SpecError) as caught:
                _act(fill={"ramp": "weight", "of": "k_value", "domain": domain})
            self.assertIn("empty or inverted", str(caught.exception))

    def test_a_direction_that_is_not_a_direction_refuses(self):
        with self.assertRaises(SpecError) as caught:
            _act(fill={"ramp": "weight", "of": "k_value", "domain": [0.0, 1.0],
                       "direction": "sideways"})
        message = str(caught.exception)
        self.assertIn("sideways", message)
        self.assertIn("ascending, descending", message)

    def test_a_ramp_with_one_colour_is_not_a_ramp(self):
        with self.assertRaises(SpecError) as caught:
            _act(ramps={"weight": [AMBER]})
        self.assertIn("at least two colours", str(caught.exception))


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class ARampOnTheFrameTests(unittest.TestCase):
    WIDTH, HEIGHT = 800, 400

    def _frame(self, **kw):
        act = _act(**kw)
        page, _ = build_act_page(act, DEFAULTS["identity"], self.WIDTH, self.HEIGHT)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=1, fps=30, width=self.WIDTH,
                     height=self.HEIGHT, alpha=False, seek=True, start=0, ground="#000000")
        shot = sorted((work / "f").glob("frame_*.png"))[0]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(shot), "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        return raw

    def _pixel(self, raw, x, y):
        index = (y * self.WIDTH + x) * 3
        return tuple(raw[index:index + 3])

    def test_three_data_are_three_colours_on_the_frame_in_ramp_order(self):
        raw = self._frame()
        centres = [self.WIDTH // 2 + x for x in (-240, 0, 240)]
        colours = [self._pixel(raw, x, self.HEIGHT // 2) for x in centres]
        self.assertEqual(len(set(colours)), 3, f"two cells painted the same: {colours}")
        brightness = [sum(colour) for colour in colours]
        self.assertEqual(brightness, sorted(brightness),
                         f"the ramp's order is not on the frame: {colours}")


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class NineThousandCellsTests(unittest.TestCase):
    """C01 is 97 by 97. A12 rendered 9,412 objects in 27 s, so that is the number to match."""

    def test_nine_thousand_four_hundred_and_nine_cells_render(self):
        side = 97
        values = [((row * side + column) % 97) / 96.0
                  for row in range(side) for column in range(side)]
        spec = {"spec_version": 2, "id": "c01-grid",
                "data": {"w": values},
                "provenance": {"w": {"class": "synthetic", "locator": "t"}},
                "ramps": {"weight": [DARK, AMBER]},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {"cells": {"over": "w", "as": "k"}},
                "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
                "objects": [{"id": "cell_{k}", "kind": "rect", "in": "cells",
                             "x": "-288 + (k - k % 97) / 97 * 6 + (k % 97) * 6",
                             "y": "-288 + ((k - k % 97) / 97) * 6",
                             "w": 5, "h": 5, "rx": 1,
                             "fill": {"ramp": "weight", "of": "k_value", "domain": [0.0, 1.0]},
                             "source": "cell {k} of the weight"}]}
        started = time.monotonic()
        act = expand(spec, NARRATION)
        for obj in act["objects"]:
            obj["source_sha256"] = source_hash(obj["source"])
        self.assertEqual(len(act["objects"]), 9409)
        page, facts = build_act_page(act, DEFAULTS["identity"], 800, 400)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=1, fps=30, width=800, height=400,
                     alpha=False, seek=True, start=0, ground="#000000")
        elapsed = time.monotonic() - started
        print(f"\n  9,409 cells: expand, build and one frame in {elapsed:.1f} s")
        self.assertEqual(facts["objects"], 9409)
        # The studio rendered 9,412 objects in 27 s; that is the number to beat.
        self.assertLess(elapsed, 30.0, f"9,409 cells took {elapsed:.1f} s")


if __name__ == "__main__":
    unittest.main()
