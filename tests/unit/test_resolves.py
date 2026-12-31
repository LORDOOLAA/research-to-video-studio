"""A resolve: one object grows out of a collection of others and keeps its ground.

ADR 0006 states the rule - the source stays on screen and the two share an edge - and
nothing has ever checked it; the learning act was fixed by hand. A declaration now says
which collection a thing resolves, the build turns that into the members' ids, and the
relationship is measured: every point has to touch one of them, and none of them may be
gone when the thing that grew from it arrives.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import tempfile
import unittest

from r2v.adapters.act import ActError, build_act_page, source_hash
from r2v.core.config import DEFAULTS
from r2v.spec.build import SpecError, expand

NARRATION = {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}
HEIGHTS = [3, 5, 4]


def _spec(gap=0, resolves="cells", cells_die=None, trace_born=None) -> dict:
    cell = {"id": "cell_{c}", "kind": "rect", "in": "cells", "x": "100 + c * 60",
            "y": "400 - c_value * 40", "w": 50, "h": "c_value * 40", "fill": "#2A2F35",
            "source": "cell {c}"}
    trace = {"id": "trace", "kind": "polyline", "in": "points", "x": "125 + c * 60",
             "y": f"{400 - gap} - c_value * 40", "stroke": "#C8CDD2", "width": 3,
             "fill": "none", "resolves": resolves, "source": "the trace"}
    if cells_die is not None:
        cell["dies"] = cells_die
    if trace_born is not None:
        trace["born"] = trace_born
    return {"spec_version": 2, "id": "resolve",
            "data": {"heights": HEIGHTS},
            "provenance": {"heights": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"cells": {"over": "heights", "as": "c"},
                            "points": {"over": "heights", "as": "c"}},
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": [cell, trace]}


def _act(**kw):
    act = expand(_spec(**kw), NARRATION)
    for obj in act["objects"]:
        obj["source_sha256"] = source_hash(obj["source"])
    return act


class ResolveDeclarationTests(unittest.TestCase):
    def test_a_resolve_names_the_members_it_grows_out_of(self):
        act = _act()
        trace = [obj for obj in act["objects"] if obj["type"] == "polyline"][0]
        self.assertEqual(trace["resolves"], ["cell_0", "cell_1", "cell_2"])

    def test_resolving_a_name_that_is_not_a_collection_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec(resolves="nonsense"), NARRATION)
        self.assertIn("not a collection", str(caught.exception))


class ResolveRefusalTests(unittest.TestCase):
    def test_a_gap_between_the_two_refuses_and_names_the_point(self):
        with self.assertRaises(ActError) as caught:
            build_act_page(_act(gap=30), DEFAULTS["identity"], 800, 600)
        message = str(caught.exception)
        self.assertIn("point 0", message)
        self.assertIn("30.0", message)

    def test_a_source_that_is_gone_before_the_resolve_refuses(self):
        with self.assertRaises(ActError) as caught:
            build_act_page(_act(cells_die=1.0, trace_born=2.0), DEFAULTS["identity"], 800, 600)
        self.assertIn("keeps its ground", str(caught.exception))


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class ResolveOnTheFrameTests(unittest.TestCase):
    def test_the_trace_touches_the_cells_it_resolves(self):
        from r2v.adapters.capture import capture_page

        act = _act()
        # the camera frames the cells: screen = (400 + x, 300 + y - 250)
        act["camera"] = [{"t": 0.0, "x": 0, "y": 250, "zoom": 1.0}]
        page, _ = build_act_page(act, DEFAULTS["identity"], 800, 600)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        capture_page(work / "act.html", work / "f", frames=1, fps=30, width=800, height=600,
                     alpha=False, seek=True, start=0, ground="#000000")
        raw = _raw(work / "f" / "frame_00000.png")
        # the cells start at world x 100, 160, 220 and the trace runs over their tops;
        # column 125 is inside the first cell
        column = 400 + 125
        ink = [y for y in range(600) if _close(_pixel(raw, 800, column, y), (200, 205, 210))]
        cell = [y for y in range(600) if _close(_pixel(raw, 800, column, y), (42, 47, 53))]
        self.assertTrue(ink, "no trace ink in the column")
        self.assertTrue(cell, "no cell in the column")
        self.assertLessEqual(min(cell) - max(ink), 3,
                             f"the trace and the cell it resolves do not touch: {max(ink)} to {min(cell)}")


def _raw(path):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout


def _pixel(raw, width, x, y):
    index = (y * width + x) * 3
    return raw[index], raw[index + 1], raw[index + 2]


def _close(pixel, colour, delta=24):
    return all(abs(pixel[i] - colour[i]) <= delta for i in range(3))
