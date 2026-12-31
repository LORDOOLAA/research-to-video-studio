"""A value at a point on a series: the tangent at a sample of a traced curve.

A05 is a tangent drawn at a sample of a curve, and it is a line whose four numbers all
come from one place on one polyline. These tests hold the ways it can be wrong to a build
failure, and measure on the frame that the tangent actually sits on the curve at the
sample and follows its slope.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.spec.build import SpecError, expand

NARRATION = {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}
RISE = [100, 60, 40, 40]   # the series; its points are declared, never typed as numbers
CURVE = [[0, 100], [100, 60], [200, 40], [300, 40]]


def _spec(objects) -> dict:
    return {"spec_version": 2, "id": "tangent",
            "data": {"rise": RISE},
            "provenance": {"rise": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"steps": {"over": "rise", "as": "i"}},
            "design_fields": ["x1", "y1", "x2", "y2"],
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": objects}


def _curve(**extra):
    base = {"id": "curve", "kind": "polyline", "in": "steps", "x": "i * 100",
            "y": "i_value", "stroke": "#C8CDD2", "width": 2, "fill": "none", "source": "c"}
    base.update(extra)
    return base


def _tangent(**extra):
    base = {"id": "tan", "kind": "line",
            "x1": {"sample": "curve", "at": 0.5, "field": "x"},
            "y1": {"sample": "curve", "at": 0.5, "field": "y"},
            "x2": {"sample": "curve", "at": 0.5, "field": "x", "along": 80},
            "y2": {"sample": "curve", "at": 0.5, "field": "y", "along": 80},
            "stroke": "#C8761E", "width": 2, "opacity": 1.0, "source": "t"}
    base.update(extra)
    return base


class SampleRefusalTests(unittest.TestCase):
    def test_a_sample_of_a_series_that_is_not_there_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec([_curve(), _tangent(x1={"sample": "nope", "at": 0.5})]), NARRATION)
        self.assertIn("nope", str(caught.exception))

    def test_a_sample_of_something_that_is_not_a_series_refuses(self):
        dot = {"id": "dot", "kind": "circle", "x": 0, "y": 0, "r": 4, "fill": "#C8CDD2",
               "source": "d"}
        with self.assertRaises(SpecError) as caught:
            expand(_spec([dot, _tangent(x1={"sample": "dot", "at": 0.5})]), NARRATION)
        self.assertIn("no points to sample", str(caught.exception))

    def test_a_sample_outside_the_series_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec([_curve(), _tangent(x1={"sample": "curve", "at": 1.5})]), NARRATION)
        self.assertIn("outside", str(caught.exception))

    def test_a_sample_of_a_series_that_moves_refuses_rather_than_sampling_its_old_shape(self):
        from r2v.spec.build import check_samples
        series = {"id": "curve", "type": "polyline", "points": CURVE,
                  "keys": {"points": [[0.0, CURVE], [1.0, [[0, 0], [10, 10]]]]}}
        marker = {"id": "tan", "type": "line", "x1": {"sample": "curve", "at": 0.5}}
        problems = check_samples([series, marker])
        self.assertEqual(len(problems), 1)
        self.assertIn("keyed", problems[0])

    def test_a_sample_field_that_means_nothing_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec([_curve(), _tangent(x1={"sample": "curve", "at": 0.5, "field": "z"})]),
                   NARRATION)
        self.assertIn("x, y or slope", str(caught.exception))


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class TangentOnTheCurveTests(unittest.TestCase):
    def test_the_tangent_starts_on_the_curve_and_follows_its_slope(self):
        from r2v.adapters.act import build_act_page, source_hash
        from r2v.adapters.capture import capture_page
        from r2v.core.config import DEFAULTS

        def obj(**kw):
            kw["source"] = kw["id"]
            kw["source_sha256"] = source_hash(kw["source"])
            return kw

        act = {"id": "tangent", "duration_s": 2.0, "world": {"width": 400, "height": 300},
               "palette": {"ground": "#000000"},
               "scenes": [{"id": "s1", "start_s": 0.0, "end_s": 2.0, "frames": 60}],
               "camera": [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
               "narration": {"scenes": []},
               "objects": [
                   obj(id="curve", type="polyline", points=CURVE, stroke="#C8CDD2",
                       width=2, fill="none"),
                   obj(id="tan", type="line",
                       x1={"sample": "curve", "at": 0.5, "field": "x"},
                       y1={"sample": "curve", "at": 0.5, "field": "y"},
                       x2={"sample": "curve", "at": 0.5, "field": "x", "along": 60},
                       y2={"sample": "curve", "at": 0.5, "field": "y", "along": 60},
                       stroke="#C8761E", width=2, opacity=1.0)]}
        page, _ = build_act_page(act, DEFAULTS["identity"], 400, 300)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=1, fps=30, width=400, height=300,
                     alpha=False, seek=True, start=0, ground="#000000")
        left, top, right, bottom = _box(work / "f" / "frame_00000.png", 400, 300)
        # half way along this curve is world (150, 50), which is screen (350, 200)
        self.assertLessEqual(abs(left - 350), 3, f"the tangent does not start on the curve: {left}")
        self.assertLessEqual(abs(bottom - 200), 3, f"the tangent does not start on the curve: {bottom}")
        # the curve falls away to the right, so the tangent must climb: its far end is
        # right of the sample and above it
        self.assertGreater(right, left + 30)
        self.assertLess(top, bottom - 5)


def _box(path, width, height, colour=(200, 118, 30), delta=14):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    xs, ys = [], []
    for y in range(height):
        row = y * width * 3
        for x in range(width):
            index = row + x * 3
            if abs(raw[index] - colour[0]) <= delta and abs(raw[index + 1] - colour[1]) <= delta \
                    and abs(raw[index + 2] - colour[2]) <= delta:
                xs.append(x)
                ys.append(y)
    if not xs:
        raise AssertionError(f"no amber pixels in {path}")
    return min(xs), min(ys), max(xs), max(ys)
