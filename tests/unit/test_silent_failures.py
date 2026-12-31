"""Nothing that resolves to nothing may render as a success.

Three defects of one shape, each of which produced a frame with something missing while
every other signal in the pipeline said the render worked:

- a tangent declared "along": "tangent_len" - a string naming a data key - expanded to a
  list, reached the page as a value that is not a number, and the multiply turned every
  coordinate into NaN. The line drew nothing.
- a sample of a series with fewer than two points, a sample of a series whose length is
  zero, and a slope of a vertical segment all return nothing, and the property was then
  skipped: the element kept its built position and the frame looked deliberate.
- an anchor to a field the target does not have resolves to nothing and was skipped the
  same way.

So a measure that is not a number refuses at build time, and a property that resolves to
something that is not a finite number fails the capture and names the object.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.adapters.act import ActError, build_act_page, source_hash
from r2v.adapters.capture import capture_page
from r2v.core.config import DEFAULTS
from r2v.core.media import MediaError
from r2v.spec.build import SpecError, expand

NARRATION = {"scenes": [{"id": "a06", "text": "one", "speech_s": 2.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 2.0}]}]}


def _spec(along=None, at=0.5, curve=((0, 0), (100, 50))) -> dict:
    sample = {"sample": "curve", "at": at, "field": "x"}
    if along is not None:
        sample["along"] = along
    tangent = {"id": "tangent", "kind": "line", "source": "the tangent",
               "x1": sample,
               "y1": {"sample": "curve", "at": at, "field": "y"},
               "x2": 10, "y2": 10, "stroke": "#FFFFFF", "width": 2}
    return {"spec_version": 2, "id": "measures",
            "data": {"curve": [list(point) for point in curve], "tangent_len": [40]},
            "provenance": {"curve": {"class": "synthetic", "locator": "t"},
                           "tangent_len": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"points": {"over": "curve", "as": "position"}},
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": [{"id": "curve", "kind": "polyline", "in": "points",
                         "x": "curve[position][0]", "y": "curve[position][1]",
                         "stroke": "#C8CDD2", "width": 2, "fill": "none",
                         "source": "the curve"},
                        tangent]}


def _act(objects, camera=None):
    for obj in objects:
        obj["source_sha256"] = source_hash(obj.get("source", "x"))
    return {"id": "t", "duration_s": 2.0, "world": {"width": 800, "height": 400},
            "camera": camera or [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": objects, "scenes": [], "palette": {}}


class AMeasureIsGeometryTests(unittest.TestCase):
    def test_an_along_that_names_a_datum_refuses_and_says_it_is_geometry(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec(along="tangent_len"), NARRATION)
        message = str(caught.exception)
        self.assertIn("along", message)
        self.assertIn("geometry", message)
        self.assertIn("rather than a binding", message)

    def test_an_along_that_comes_out_as_a_number_is_allowed(self):
        act = expand(_spec(along="tangent_len[0]"), NARRATION)
        tangent = [obj for obj in act["objects"] if obj["id"] == "tangent"][0]
        self.assertEqual(tangent["x1"]["along"], 40)

    def test_an_at_that_is_not_a_number_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec(at="halfway"), NARRATION)
        self.assertIn("at", str(caught.exception))

    def test_a_turn_that_is_not_a_number_refuses_at_the_page(self):
        act = expand(_spec(along="tangent_len[0]"), NARRATION)
        tangent = [obj for obj in act["objects"] if obj["id"] == "tangent"][0]
        tangent["x1"]["turn"] = "wide"
        with self.assertRaises(ActError) as caught:
            build_act_page(act, DEFAULTS["identity"], 800, 400)
        message = str(caught.exception)
        self.assertIn("turn", message)
        self.assertIn("is not a number", message)


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class AResolvedNothingTests(unittest.TestCase):
    def _capture(self, act, **kw):
        page, _ = build_act_page(act, DEFAULTS["identity"], 800, 400)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        report = capture_page(work / "act.html", work / "f", frames=1, fps=30, width=800,
                              height=400, alpha=False, seek=True, start=0,
                              ground="#000000", **kw)
        self.frame = sorted((work / "f").glob("frame_*.png"))[0]
        return report

    def _bright_pixels(self) -> int:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.frame), "-f",
                              "rawvideo", "-pix_fmt", "rgb24", "-"],
                             capture_output=True, check=True).stdout
        return sum(1 for i in range(0, len(raw), 3) if raw[i] > 120)

    def test_a_sample_of_a_series_with_no_length_fails_the_run_and_names_the_object(self):
        act = _act([{"id": "curve", "type": "polyline", "points": [[0, 0], [0, 0]],
                     "stroke": "#C8CDD2", "width": 2, "source": "the curve"},
                    {"id": "dot", "type": "circle", "r": 6, "fill": "#E8A33D", "y": 0,
                     "x": {"sample": "curve", "at": 0.5, "field": "x"},
                     "source": "the dot"}])
        with self.assertRaises(MediaError) as caught:
            self._capture(act)
        message = str(caught.exception)
        self.assertIn("dot", message)
        self.assertIn("not a number", message)

    def test_a_position_that_is_nan_fails_the_run(self):
        act = _act([{"id": "line", "type": "polyline",
                     "points": [[0, 0], [float("nan"), 0]], "stroke": "#C8CDD2",
                     "width": 2, "source": "the line"}])
        with self.assertRaises(MediaError) as caught:
            self._capture(act)
        self.assertIn("line", str(caught.exception))

    def test_a_text_that_resolves_to_nothing_fails_the_run(self):
        act = _act([{"id": "curve", "type": "polyline", "points": [[0, 0], [0, 0]],
                     "stroke": "#C8CDD2", "width": 2, "source": "the curve"},
                    {"id": "figure", "type": "text", "x": 0, "y": 0, "size": 40,
                     "fill": "#FFFFFF", "source": "the figure",
                     "text": {"sample": "curve", "at": 0.5, "field": "x"}}])
        with self.assertRaises(MediaError) as caught:
            self._capture(act)
        self.assertIn("figure", str(caught.exception))

    def test_a_text_track_that_holds_nan_fails_the_run(self):
        act = _act([{"id": "figure", "type": "text", "x": 0, "y": 0, "size": 40,
                     "fill": "#FFFFFF", "source": "the figure",
                     "keys": {"text": [[0.0, float("nan")], [1.0, float("nan")]]}}])
        with self.assertRaises(MediaError) as caught:
            self._capture(act)
        self.assertIn("figure", str(caught.exception))

    def test_a_text_that_resolves_to_a_number_is_written(self):
        act = _act([{"id": "curve", "type": "polyline", "points": [[0, 0], [100, 50]],
                     "stroke": "#C8CDD2", "width": 2, "source": "the curve"},
                    {"id": "figure", "type": "text", "x": -60, "y": 0, "size": 40,
                     "fill": "#FFFFFF", "source": "the figure",
                     "text": {"sample": "curve", "at": 0.5, "field": "x"}}])
        report = self._capture(act)
        self.assertEqual(report.get("unresolved_ids"), [])
        # the number reached the screen: text that resolves through a sample used to be
        # written as an attribute and silently ignored, so the frame had no ink at all
        self.assertGreater(self._bright_pixels(), 40, "the resolved text was not written")

    def test_a_sample_of_a_real_series_still_renders(self):
        act = _act([{"id": "curve", "type": "polyline", "points": [[0, 0], [100, 50]],
                     "stroke": "#C8CDD2", "width": 2, "source": "the curve"},
                    {"id": "dot", "type": "circle", "r": 6, "fill": "#E8A33D", "y": 0,
                     "x": {"sample": "curve", "at": 0.5, "field": "x"},
                     "source": "the dot"}])
        report = self._capture(act)
        self.assertEqual(report.get("unresolved_ids"), [])

    def test_an_anchor_to_a_field_the_target_lacks_fails_the_run(self):
        act = _act([{"id": "node", "type": "circle", "r": 6, "fill": "#E8A33D", "x": 10,
                     "y": 0, "source": "the node"},
                    {"id": "edge", "type": "line", "y1": 0, "y2": 0, "x2": 100,
                     "stroke": "#C8CDD2", "width": 2, "source": "the edge",
                     "x1": {"anchor": "node", "field": "w"}}])
        with self.assertRaises(MediaError) as caught:
            self._capture(act)
        self.assertIn("edge", str(caught.exception))

    def test_an_anchor_that_resolves_still_renders(self):
        act = _act([{"id": "node", "type": "circle", "r": 6, "fill": "#E8A33D", "x": 10,
                     "y": 0, "source": "the node"},
                    {"id": "edge", "type": "line", "y1": 0, "y2": 0, "x2": 100,
                     "stroke": "#C8CDD2", "width": 2, "source": "the edge",
                     "x1": {"anchor": "node", "field": "x"}}])
        self.assertEqual(self._capture(act).get("unresolved_ids"), [])


if __name__ == "__main__":
    unittest.main()
