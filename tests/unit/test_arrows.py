"""An arrow is a line with a head, and the head belongs to the line.

A06 is the tangent at a sample plus a direction. The head is a property of the line rather
than two more strokes that happen to meet, because a scene's object count should say what
the scene is about - an arrow is one thing.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.adapters.act import ActError, build_act_page, source_hash
from r2v.core.config import DEFAULTS


def _obj(**kw):
    kw["source"] = kw["id"]
    kw["source_sha256"] = source_hash(kw["source"])
    return kw


def _act(objects, camera=None, duration=3.0):
    return {"id": "arrow", "duration_s": duration,
            "world": {"width": 400, "height": 300}, "palette": {"ground": "#000000"},
            "scenes": [{"id": "s1", "start_s": 0.0, "end_s": duration, "frames": 90}],
            "camera": camera or [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
            "narration": {"scenes": []}, "objects": objects}


def _arrow(**kw):
    base = {"id": "shaft", "type": "line", "x1": -80, "y1": 0, "x2": 40, "y2": 0,
            "stroke": "#C8761E", "width": 2, "opacity": 1.0,
            "head": {"length": 20, "angle": 0.45}}
    base.update(kw)
    return _obj(**base)


class ArrowRefusalTests(unittest.TestCase):
    def test_a_head_with_no_length_refuses(self):
        with self.assertRaises(ActError) as caught:
            build_act_page(_act([_arrow(head={"angle": 0.45})]), DEFAULTS["identity"], 400, 300)
        self.assertIn("length", str(caught.exception))

    def test_a_head_wider_than_a_right_angle_refuses(self):
        with self.assertRaises(ActError) as caught:
            build_act_page(_act([_arrow(head={"length": 20, "angle": 2.0})]),
                           DEFAULTS["identity"], 400, 300)
        self.assertIn("1.5708", str(caught.exception))

    def test_a_head_on_something_that_is_not_a_line_refuses(self):
        # the property map catches this one first, which is the right place for it
        dot = _obj(id="dot", type="circle", x=0, y=0, r=6, fill="#C8761E",
                   head={"length": 10})
        with self.assertRaises(ActError) as caught:
            build_act_page(_act([dot]), DEFAULTS["identity"], 400, 300)
        self.assertIn("a circle does not have head", str(caught.exception))

    def test_a_head_in_a_projected_act_refuses(self):
        camera = [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0, "elevation": 0.2,
                   "distance": 900, "perspective": 900}]
        with self.assertRaises(ActError) as caught:
            build_act_page(_act([_arrow()], camera=camera), DEFAULTS["identity"], 400, 300)
        self.assertIn("wrong place", str(caught.exception))


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class ArrowHeadTests(unittest.TestCase):
    def test_the_head_sits_at_the_tip_and_follows_it(self):
        act = _act([_arrow(keys={"x2": [[0.0, 40], [2.0, -20]]})])
        page, _ = build_act_page(act, DEFAULTS["identity"], 400, 300)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        spans = {}
        for name, frame in (("start", 0), ("end", 60)):
            from r2v.adapters.capture import capture_page
            capture_page(work / "act.html", work / name, frames=1, fps=30, width=400,
                         height=300, alpha=False, seek=True, start=frame, ground="#000000")
            spans[name] = _box(work / name / f"frame_{frame:05d}.png")
        # the shaft's tip travels from screen x 240 to 180; the head is at the tip both
        # times, and its strokes stand off the shaft, so the box is taller than a bare line
        self.assertAlmostEqual(spans["start"][2], 240, delta=2)
        self.assertAlmostEqual(spans["end"][2], 180, delta=2)
        self.assertGreater(spans["start"][3] - spans["start"][1], 8,
                           "the head does not stand off the shaft")


def _box(path, width=400, height=300, colour=(200, 118, 30), delta=20):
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
