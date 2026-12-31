"""A word is a word, a constant is held, and a figure can be written to a decimal.

Three defects of one family, all of them silent:

- a text value was resolved as a binding when the word happened to equal a data key, so a
  label reading "loss" rendered the whole loss array;
- a text track with one keyframe was skipped, because a track needed two points, so a
  figure that never changes was never drawn and nothing said so;
- a numeric text track could only round to an integer, so a scene that had to show 99.6
  could show 100 or a typed string that lost its link to the ledger.

Each is answered by a rule with a refusal that names it, and the last is measured on the
frame as well as in the declaration.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.adapters.act import (_FORMAT_JS, ActError, build_act_page, format_number,
                              source_hash)
from r2v.core.config import DEFAULTS
from r2v.spec.build import SpecError, expand

NARRATION = {"scenes": [{"id": "a17", "text": "one", "speech_s": 4.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 4.0}]}]}
INK = "#FFFFFF"


def _spec(text="a label", track=None, fmt=None, data=None) -> dict:
    obj = {"id": "figure", "kind": "text", "x": 0, "y": 0, "size": 40, "fill": INK,
           "source": "the figure from the rate series"}
    if track is None:
        obj["text"] = text
    else:
        obj["keys"] = {"text": track}
    if fmt is not None:
        obj["format"] = fmt
    return {"spec_version": 2, "id": "text-values",
            "data": data or {"rate": [0.9964, 0.4973]},
            "provenance": {"rate": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": [obj]}


def _act(**kw):
    act = expand(_spec(**kw), NARRATION)
    for obj in act["objects"]:
        obj["source_sha256"] = source_hash(obj["source"])
    return act


class AWordIsAWordTests(unittest.TestCase):
    def test_a_label_that_is_a_datum_name_refuses_and_names_both_ways_out(self):
        with self.assertRaises(SpecError) as caught:
            _act(text="rate")
        message = str(caught.exception)
        self.assertIn("is the name of a datum", message)
        self.assertIn("=rate", message)
        self.assertIn('="rate"', message)

    def test_the_word_is_written_as_a_quoted_expression(self):
        act = _act(text='="rate"')
        self.assertEqual(act["objects"][0]["text"], "rate")

    def test_a_marked_binding_is_the_value(self):
        act = _act(text="=rate[0]")
        self.assertAlmostEqual(act["objects"][0]["text"], 0.9964)

    def test_a_word_that_merely_contains_a_name_is_a_literal(self):
        act = _act(text="the rate of change")
        self.assertEqual(act["objects"][0]["text"], "the rate of change")


class ATrackIsDataTests(unittest.TestCase):
    def test_an_equals_sign_on_a_track_refuses_and_names_the_spelling_that_works(self):
        with self.assertRaises(SpecError) as caught:
            _act(track=[[0.0, "=rate[0]"], [1.0, "=rate[1]"]])
        message = str(caught.exception)
        self.assertIn("a track value is a binding already", message)
        self.assertIn("'rate[0]'", message)

    def test_a_bare_binding_on_a_track_is_the_value(self):
        act = _act(track=[[0.0, "rate[0]"], [1.0, "rate[1]"]])
        self.assertEqual(act["objects"][0]["keys"]["text"], [[0.0, 0.9964], [1.0, 0.4973]])


class AConstantIsHeldTests(unittest.TestCase):
    def test_one_keyframe_holds_its_value(self):
        act = _act(track=[[0.0, "42"]])
        self.assertEqual(act["objects"][0]["keys"]["text"], [[0.0, "42"]])


class AFormatWritesTheFigureTests(unittest.TestCase):
    def test_a_rate_is_written_to_one_decimal_with_a_suffix(self):
        fmt = {"scale": 100, "decimals": 1, "suffix": "%"}
        self.assertEqual(format_number(0.9964, fmt), "99.6%")
        self.assertEqual(format_number(0.4973, fmt), "49.7%")

    def test_a_static_number_is_written_with_its_format(self):
        act = _act(text="=rate[0]", fmt={"scale": 100, "decimals": 1, "suffix": "%"})
        page, _ = build_act_page(act, DEFAULTS["identity"], 800, 400)
        self.assertIn(">99.6%<", page)

    def test_without_a_format_the_number_is_the_number(self):
        self.assertEqual(format_number(0.9964), "0.9964")
        self.assertEqual(format_number(100.0), "100")

    def test_an_unknown_format_key_refuses_and_lists_the_ones_that_work(self):
        with self.assertRaises(SpecError) as caught:
            _act(fmt={"decimal_places": 1})
        message = str(caught.exception)
        self.assertIn("decimal_places", message)
        self.assertIn("scale, decimals, suffix", message)

    def test_a_decimal_count_that_is_not_a_whole_number_refuses(self):
        with self.assertRaises(SpecError) as caught:
            _act(fmt={"decimals": 1.5})
        self.assertIn("is not a decimal count", str(caught.exception))

    def test_a_scale_that_is_not_a_number_refuses(self):
        with self.assertRaises(SpecError) as caught:
            _act(fmt={"scale": "hundred"})
        self.assertIn("is not a number to multiply by", str(caught.exception))

    def test_a_static_text_that_is_not_a_finite_number_refuses(self):
        act = _act(text="=float('inf')")
        with self.assertRaises(ActError) as caught:
            build_act_page(act, DEFAULTS["identity"], 800, 400)
        message = str(caught.exception)
        self.assertIn("figure", message)
        self.assertIn("not a number", message)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_page_rounds_the_way_the_builder_rounds(self):
        cases = [[0.9964, {"scale": 100, "decimals": 1, "suffix": "%"}],
                 [0.4973, {"scale": 100, "decimals": 1, "suffix": "%"}],
                 [0.25, {"decimals": 1}], [0.5, {"decimals": 0}], [2.5, {"decimals": 0}],
                 [-0.25, {"decimals": 1}], [0.9964, None], [100.0, None], [42.0, {}]]
        script = (_FORMAT_JS + "\nconst cases = " + json.dumps(cases) + ";\n"
                  "console.log(JSON.stringify(cases.map(([v, f]) => r2vFormat(v, f))));")
        out = subprocess.run(["node", "-e", script], capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout),
                         [format_number(value, fmt) for value, fmt in cases])


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class AFormatOnTheFrameTests(unittest.TestCase):
    WIDTH, HEIGHT = 800, 400

    def _ink(self, start, frames=1):
        from r2v.adapters.capture import capture_page

        act = _act(track=[[0.0, 0.9964]],
                   fmt={"scale": 100, "decimals": 1, "suffix": "%"})
        page, _ = build_act_page(act, DEFAULTS["identity"], self.WIDTH, self.HEIGHT)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=frames, fps=30, width=self.WIDTH,
                     height=self.HEIGHT, alpha=False, seek=True, start=start, ground="#000000")
        shot = sorted((work / "f").glob("frame_*.png"))[0]
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(shot),
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        # the text sits at world (0, 0) with the camera at (0, 0), so its baseline is the
        # middle of the frame and the glyphs run above and to the right of it
        return sum(1 for x in range(self.WIDTH // 2, self.WIDTH // 2 + 120)
                   for y in range(self.HEIGHT // 2 - 40, self.HEIGHT // 2 + 10)
                   if raw[(y * self.WIDTH + x) * 3] > 120)

    def test_a_one_key_track_is_drawn_and_holds(self):
        first, later = self._ink(0.0), self._ink(2.0)
        self.assertGreater(first, 40, "the single-key figure was never drawn")
        self.assertGreater(later, 40, "the single-key figure did not hold")


if __name__ == "__main__":
    unittest.main()
