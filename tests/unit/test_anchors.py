"""An anchor is a property that resolves to another object's position.

A01 is a network of nodes and edges, and it is the first scene of the film, so "a line
whose endpoint is the point of node k" is not a decoration. These tests hold the three
ways it can be wrong to a build failure, and one that proves an edge follows a node that
moves, measured on rendered pixels rather than on the page text.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

from r2v.spec.build import SpecError, expand

ROOT = pathlib.Path(__file__).resolve().parents[2]
NARRATION = {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                         "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}


def _spec(objects, collections=None) -> dict:
    data = {"n": 3}
    return {"spec_version": 2, "id": "net",
            "data": data,
            "provenance": {"n": {"class": "synthetic", "locator": "t"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": collections or {},
            # the edge's endpoints are geometry the scene chooses, not figures about the
            # subject, so they are declared design fields the way a stroke width is
            "design_fields": ["x1", "y1", "x2", "y2"],
            "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
            "objects": objects}


def _node(**extra):
    base = {"id": "node", "kind": "circle", "x": 0, "y": 0, "r": 8, "fill": "#C8CDD2",
            "source": "n"}
    base.update(extra)
    return base


def _edge(**extra):
    base = {"id": "edge", "kind": "line", "x1": {"anchor": "node", "field": "x"},
            "y1": 0, "x2": 120, "y2": 0, "stroke": "#C8761E", "width": 2, "source": "e"}
    base.update(extra)
    return base


class AnchorRefusalTests(unittest.TestCase):
    def test_an_anchor_to_an_object_that_is_not_there_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec([_node(), _edge(x1={"anchor": "node_9", "field": "x"})]), NARRATION)
        self.assertIn("node_9", str(caught.exception))
        self.assertIn("not an object in this act", str(caught.exception))

    def test_an_anchor_to_a_field_the_target_does_not_have_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(_spec([_node(), _edge(x1={"anchor": "node", "field": "w"})]), NARRATION)
        message = str(caught.exception)
        self.assertIn("'w'", message)
        self.assertIn("It has:", message)

    def test_anchors_that_point_at_each_other_refuse(self):
        first = _node(id="a", x={"anchor": "b", "field": "x"})
        second = _node(id="b", x={"anchor": "a", "field": "x"})
        with self.assertRaises(SpecError) as caught:
            expand(_spec([first, second]), NARRATION)
        self.assertIn("circle", str(caught.exception))

    def test_an_anchor_reaches_the_act_as_the_object_it_names(self):
        act = expand(_spec([_node(), _edge()]), NARRATION)
        edge = [obj for obj in act["objects"] if obj["id"] == "edge"][0]
        self.assertEqual(edge["x1"], {"anchor": "node", "field": "x"})

    def test_a_target_id_may_be_an_expression_in_the_collection(self):
        spec = _spec(
            [{"id": "node_{k}", "kind": "circle", "in": "nodes", "x": "k * 100", "y": 0,
              "r": 8, "fill": "#C8CDD2", "source": "n"},
             {"id": "edge_{k}", "kind": "line", "in": "edges",
              "x1": {"anchor": "node_{k}", "field": "x"}, "y1": 0,
              "x2": {"anchor": "node_{k+1}", "field": "x"}, "y2": 0,
              "stroke": "#C8761E", "width": 2, "source": "e"}],
            {"nodes": {"repeat": {"count": "n"}, "as": "k"},
             "edges": {"repeat": {"count": "n"}, "as": "k", "where": "k < n - 1"}})
        act = expand(spec, NARRATION)
        edges = [obj for obj in act["objects"] if obj["type"] == "line"]
        self.assertEqual(len(edges), 2)
        self.assertEqual(edges[1]["x2"], {"anchor": "node_2", "field": "x"})


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"),
                     "needs node and ffmpeg")
class AnchorFollowTests(unittest.TestCase):
    """An edge follows the node it is anchored to, measured on the frame."""

    def test_an_edge_follows_a_node_that_moves(self):
        from r2v.adapters.act import build_act_page, source_hash
        from r2v.adapters.capture import capture_page
        from r2v.core.config import DEFAULTS

        def obj(**kw):
            kw["source"] = kw["id"]
            kw["source_sha256"] = source_hash(kw["source"])
            return kw

        act = {"id": "net", "duration_s": 3.0, "world": {"width": 400, "height": 300},
               "palette": {"ground": "#000000"},
               "scenes": [{"id": "s1", "start_s": 0.0, "end_s": 3.0, "frames": 90}],
               "camera": [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
               "narration": {"scenes": []},
               "objects": [
                   obj(id="node", type="circle", x=-60, y=0, r=8, fill="#C8CDD2",
                       keys={"x": [[0.0, -60], [2.0, 40]]}),
                   obj(id="edge", type="line", x1={"anchor": "node", "field": "x"},
                       y1=0, x2=120, y2=0, stroke="#C8761E", width=2, opacity=1.0)]}
        page, _ = build_act_page(act, DEFAULTS["identity"], 400, 300)
        work = pathlib.Path(tempfile.mkdtemp())
        (work / "act.html").write_text(page)
        spans = {}
        for name, frame in (("start", 0), ("end", 60)):
            capture_page(work / "act.html", work / name, frames=1, fps=30, width=400,
                         height=300, alpha=False, seek=True, start=frame, ground="#000000")
            spans[name] = _amber_span(work / name / f"frame_{frame:05d}.png", 400, 300)
        # the node travels from screen x 140 to 240, so the anchored end of the line
        # travels with it: the line gets shorter and starts further right.
        self.assertLess(spans["start"][0], spans["end"][0] - 50,
                        f"the edge did not follow the node: {spans}")
        self.assertAlmostEqual(spans["start"][1], spans["end"][1], delta=2)


def _amber_span(path, width, height, colour=(200, 118, 30), delta=12):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    xs = []
    for y in range(height):
        row = y * width * 3
        for x in range(width):
            index = row + x * 3
            if abs(raw[index] - colour[0]) <= delta and abs(raw[index + 1] - colour[1]) <= delta \
                    and abs(raw[index + 2] - colour[2]) <= delta:
                xs.append(x)
    if not xs:
        raise AssertionError(f"no amber pixels in {path}")
    return min(xs), max(xs)
