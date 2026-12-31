"""A keyed property must reach the element, or the build must refuse it.

A keyed width was read into a local and never written, so three bars that grow from 0 to
586, 821 and 1144 rendered as stubs and the act looked finished. A stub is the worst kind
of failure: it is a plausible small element rather than a visible error. These tests
assert the behaviour per property, and the refusal for the properties a projecting camera
cannot carry.
"""
from __future__ import annotations

import pathlib
import shutil
import unittest

from r2v.adapters.act import ActError, build_act_page, source_hash
from r2v.core.config import DEFAULTS

CAPTURE = pathlib.Path(__file__).resolve().parents[2] / "tools" / "capture_frames.mjs"


def _obj(**kw):
    kw["source"] = kw["id"]
    kw["source_sha256"] = source_hash(kw["source"])
    return kw


def _act(objects, camera=None, duration=3.0):
    return {"id": "keyed", "duration_s": duration,
            "world": {"width": 240, "height": 140}, "palette": {"ground": "#000000"},
            "scenes": [{"id": "s1", "start_s": 0.0, "end_s": duration, "frames": 60}],
            "camera": camera or [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
            "narration": {"scenes": []}, "objects": objects}


class KeyedGeometryRefusalTests(unittest.TestCase):
    """The properties a projecting camera cannot carry are refused, and named."""

    def test_a_keyed_width_in_a_projected_act_refuses(self):
        act = _act([_obj(id="bar", type="rect", x=0, y=0, w=10, h=10, fill="#C8761E",
                         keys={"w": [[0.0, 10], [2.0, 80]]})],
                   camera=[{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0,
                            "elevation": 0.2, "distance": 900, "perspective": 900}])
        with self.assertRaises(ActError) as caught:
            build_act_page(act, DEFAULTS["identity"], 240, 140)
        message = str(caught.exception)
        self.assertIn("'w' is keyed", message)
        self.assertIn("x, y, r", message)

    def test_a_property_the_kind_does_not_have_cannot_be_keyed(self):
        act = _act([_obj(id="dot", type="circle", x=0, y=0, r=4, fill="#C8761E",
                         keys={"width": [[0.0, 2], [2.0, 8]]})])
        with self.assertRaises(ActError) as caught:
            build_act_page(act, DEFAULTS["identity"], 240, 140)
        self.assertIn("cannot be keyed on 'width'", str(caught.exception))


class KeyedGeometryRenderTests(unittest.TestCase):
    """Each keyed property moves the thing it names, measured on rendered pixels."""

    def setUp(self):
        if not shutil.which("node") or not CAPTURE.exists():
            self.skipTest("the capture driver needs node")

    def _frames(self, objects, size=(240, 140)):
        import json
        import tempfile

        from r2v.adapters.capture import capture_page

        page, _ = build_act_page(_act(objects), DEFAULTS["identity"], *size)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        out = {}
        for name, frame in (("start", 0), ("end", 60)):
            capture_page(work / "act.html", work / name, frames=1, fps=30,
                         width=size[0], height=size[1], alpha=False, seek=True,
                         start=frame, ground="#000000")
            out[name] = json.loads(json.dumps(str(work / name / f"frame_{frame:05d}.png")))
        return out

    def _box(self, path, colour=(200, 118, 30), delta=24):
        from PIL import Image  # noqa: PLC0415  (only these tests need it)

        image = Image.open(path).convert("RGB")
        width, height = image.size
        pixels = image.load()
        xs, ys = [], []
        for y in range(height):
            for x in range(width):
                r, g, b = pixels[x, y]
                if abs(r - colour[0]) <= delta and abs(g - colour[1]) <= delta \
                        and abs(b - colour[2]) <= delta:
                    xs.append(x)
                    ys.append(y)
        if not xs:
            return None
        return min(xs), min(ys), max(xs), max(ys)

    def test_a_keyed_width_grows_the_element(self):
        frames = self._frames([_obj(id="bar", type="rect", x=-100, y=-10, w=10, h=20,
                                    fill="#C8761E", keys={"w": [[0.0, 10], [2.0, 60]]})])
        start = self._box(frames["start"])
        end = self._box(frames["end"])
        self.assertIsNotNone(start)
        self.assertIsNotNone(end)
        self.assertGreater(end[2] - end[0], (start[2] - start[0]) * 2,
                           f"width did not grow: {start} -> {end}")

    def test_a_keyed_height_grows_the_element(self):
        frames = self._frames([_obj(id="tall", type="rect", x=-10, y=-10, w=20, h=10,
                                    fill="#C8761E", keys={"h": [[0.0, 10], [2.0, 60]]})])
        start = self._box(frames["start"])
        end = self._box(frames["end"])
        self.assertGreater(end[3] - end[1], (start[3] - start[1]) * 2,
                           f"height did not grow: {start} -> {end}")

    def test_a_keyed_radius_grows_the_element(self):
        frames = self._frames([_obj(id="dot", type="circle", x=0, y=0, r=4,
                                    fill="#C8761E", keys={"r": [[0.0, 4], [2.0, 24]]})])
        start = self._box(frames["start"])
        end = self._box(frames["end"])
        self.assertGreater(end[2] - end[0], (start[2] - start[0]) * 2,
                           f"radius did not grow: {start} -> {end}")

    def test_a_keyed_position_moves_the_element(self):
        frames = self._frames([_obj(id="dot", type="circle", x=-80, y=0, r=8,
                                    fill="#C8761E", keys={"x": [[0.0, -80], [2.0, 0]]})])
        start = self._box(frames["start"])
        end = self._box(frames["end"])
        self.assertLess(start[0], end[0], f"the dot did not move right: {start} -> {end}")


class KeyedPointsTests(unittest.TestCase):
    def test_a_numeric_points_track_refuses(self):
        act = _act([_obj(id="curve", type="polyline", points="0,0 10,10", stroke="#C8761E",
                         keys={"points": [[0.0, 1], [2.0, 2]]})])
        with self.assertRaises(ActError) as caught:
            build_act_page(act, DEFAULTS["identity"], 240, 140)
        self.assertIn("list of points", str(caught.exception))
