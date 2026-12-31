"""B15's reflection: two copies of one thing placed by an anchor and a sign.

The act list says B15's diagram needs "a component - a mirror or a paired-arrow device -
not in the four kinds". This test asks whether that is true. A reflection about a vertical
axis is the same shape placed again with x negated, so the four kinds plus a binding
already say it: no fifth kind, no new property. What the shape could not do is *verify*
that the second copy is a reflection; that is measured here on the frame, which is the
only place a wrong mirror would show.

The refusal is the one that keeps this honest: there is no "mirror" property, and asking
for one refuses by name rather than rendering a copy that is silently not mirrored.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.adapters.act import ActError, build_act_page, source_hash
from r2v.core.config import DEFAULTS
from r2v.spec.build import expand

NARRATION = {"scenes": [{"id": "b15", "text": "one", "speech_s": 1.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}
VALUES = [1, 2, 4, 3, 2]
ACCENT = "#E8A33D"
MIRROR = "#C8CDD2"
AXIS = "#3A4048"


def _spec(mirror_sign=-1) -> dict:
    """The left copy, and the right copy with its x placed by a sign.

    mirror_sign is -1 for a true reflection and 1 for the same copy twice, which is the
    mistake this test exists to catch: a second copy that is not mirrored still renders.
    """
    dot = {"id": "left_{c}", "kind": "circle", "in": "left", "x": "-400 + c * 80",
           "y": "-150 + c_value * 50", "r": 7, "fill": ACCENT, "source": "left {c}"}
    copy = {"id": "right_{c}", "kind": "circle", "in": "right",
            "x": f"{mirror_sign} * (-400 + c * 80)", "y": "-150 + c_value * 50",
            "r": 7, "fill": MIRROR, "source": "right {c}"}
    left_line = {"id": "left_line", "kind": "polyline", "in": "left", "x": "-400 + c * 80",
                 "y": "-150 + c_value * 50", "stroke": ACCENT, "width": 2, "fill": "none",
                 "source": "the left form"}
    right_line = {"id": "right_line", "kind": "polyline", "in": "right",
                  "x": f"{mirror_sign} * (-400 + c * 80)", "y": "-150 + c_value * 50",
                  "stroke": MIRROR, "width": 2, "fill": "none", "source": "the right form"}
    axis = {"id": "axis", "kind": "line", "x1": 0, "y1": -260, "x2": 0, "y2": 260,
            "stroke": AXIS, "width": 2, "opacity": 1.0}
    toward = {"id": "toward", "kind": "line", "x1": -200, "y1": 50, "x2": -20, "y2": 50,
              "stroke": ACCENT, "width": 2, "opacity": 1.0,
              "head": {"length": 14, "angle": 0.45}}
    back = {"id": "back", "kind": "line", "x1": 200, "y1": 50, "x2": 20, "y2": 50,
            "stroke": MIRROR, "width": 2, "opacity": 1.0,
            "head": {"length": 14, "angle": 0.45}}
    return {"spec_version": 2, "id": "reflection",
            "data": {"values": VALUES},
            "provenance": {"values": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"left": {"over": "values", "as": "c"},
                            "right": {"over": "values", "as": "c"}},
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": [axis, dot, copy, left_line, right_line, toward, back]}


def _act(**kw):
    act = expand(_spec(**kw), NARRATION)
    for obj in act["objects"]:
        obj["source_sha256"] = source_hash(obj["source"])
    return act


def _at(act, oid):
    return [obj for obj in act["objects"] if obj["id"] == oid][0]


class ReflectionIsASignTests(unittest.TestCase):
    def test_the_second_copy_is_the_first_with_x_negated(self):
        act = _act()
        for index in range(len(VALUES)):
            left = _at(act, f"left_{index}")
            right = _at(act, f"right_{index}")
            self.assertAlmostEqual(right["x"], -left["x"], places=6)
            self.assertAlmostEqual(right["y"], left["y"], places=6)

    def test_the_arrow_pair_converges_on_the_axis(self):
        act = _act()
        toward, back = _at(act, "toward"), _at(act, "back")
        self.assertGreater(toward["x2"], toward["x1"])
        self.assertLess(back["x2"], back["x1"])
        self.assertAlmostEqual(toward["x2"], -back["x2"], places=6)

    def test_there_is_no_mirror_property_and_asking_for_one_refuses(self):
        act = _act()
        _at(act, "right_line")["mirror"] = True
        with self.assertRaises(ActError) as caught:
            build_act_page(act, DEFAULTS["identity"], 1200, 700)
        message = str(caught.exception)
        self.assertIn("mirror", message)
        self.assertIn("It has:", message)


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class ReflectionOnTheFrameTests(unittest.TestCase):
    WIDTH, HEIGHT = 1200, 700

    def _frame(self, **kw):
        from r2v.adapters.capture import capture_page

        act = _act(**kw)
        page, _ = build_act_page(act, DEFAULTS["identity"], self.WIDTH, self.HEIGHT)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=1, fps=30, width=self.WIDTH,
                     height=self.HEIGHT, alpha=False, seek=True, start=0, ground="#000000")
        return _raw(work / "f" / "frame_00000.png")

    def _ink_near(self, raw, x, y, colour, reach=4):
        for dy in range(-reach, reach + 1):
            for dx in range(-reach, reach + 1):
                if 0 <= x + dx < self.WIDTH and 0 <= y + dy < self.HEIGHT:
                    if _close(_pixel(raw, self.WIDTH, x + dx, y + dy), colour):
                        return True
        return False

    def test_every_dot_has_its_reflection_across_the_axis(self):
        raw = self._frame()
        axis_x = self.WIDTH // 2  # world x 0 with the camera at (0, 0), zoom 1
        self.assertTrue(self._ink_near(raw, axis_x, 350, _rgb(AXIS), reach=2),
                        "no axis at the middle column")
        for index, value in enumerate(VALUES):
            sx = axis_x + (-400 + index * 80)
            sy = self.HEIGHT // 2 + (-150 + value * 50)
            self.assertTrue(self._ink_near(raw, sx, sy, _rgb(ACCENT)),
                            f"the source dot {index} is not where the binding puts it")
            self.assertTrue(self._ink_near(raw, 2 * axis_x - sx, sy, _rgb(MIRROR)),
                            f"dot {index} has no reflection at column {2 * axis_x - sx}")

    def test_a_second_copy_that_is_not_mirrored_fails_this_test(self):
        """The measurement has to be able to fail, or it is decoration."""
        raw = self._frame(mirror_sign=1)
        axis_x = self.WIDTH // 2
        sx = axis_x + (-400 + 0 * 80)
        sy = self.HEIGHT // 2 + (-150 + VALUES[0] * 50)
        self.assertFalse(self._ink_near(raw, 2 * axis_x - sx, sy, _rgb(MIRROR)),
                         "an unmirrored copy passed as a reflection")


def _raw(path):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout


def _rgb(colour):
    return tuple(int(colour[index:index + 2], 16) for index in (1, 3, 5))


def _pixel(raw, width, x, y):
    index = (y * width + x) * 3
    return raw[index], raw[index + 1], raw[index + 2]


def _close(pixel, colour, delta=24):
    return all(abs(pixel[i] - colour[i]) <= delta for i in range(3))
