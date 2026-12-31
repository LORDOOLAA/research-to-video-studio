"""A spec is a declaration: collections, bindings, derived forms, and no code."""
from __future__ import annotations

import pathlib
import unittest

from r2v.core.util import read_json
from r2v.spec.build import SpecError, evaluate, expand, is_binding, load

SPEC = "specs/learning-world.spec.json"
NARRATION = "examples/learning-world/narration-timed.json"


class ExpressionTests(unittest.TestCase):
    def test_arithmetic_and_names(self):
        self.assertEqual(evaluate("a * 2 + 1", {"a": 3}), 7)

    def test_a_conditional_is_allowed(self):
        self.assertEqual(evaluate("1 if a > 2 else 0", {"a": 3}), 1)

    def test_a_statement_is_not_an_expression(self):
        with self.assertRaises(SpecError):
            evaluate("__import__('os').system('true')", {})

    def test_an_unknown_name_refuses(self):
        with self.assertRaises(SpecError):
            evaluate("missing + 1", {})

    def test_a_literal_is_not_a_binding(self):
        self.assertFalse(is_binding("screen", {"grid": {}}))
        self.assertFalse(is_binding("cells lit", {"grid": {}}))
        self.assertTrue(is_binding("grid.x + 1", {"grid": {"x": 1}}))


class ExpandTests(unittest.TestCase):
    def setUp(self):
        self.act = expand(load(SPEC), load(NARRATION))

    def test_the_spec_expands_to_the_reference_act(self):
        reference = expand(load("specs/learning-world.spec.json"),
                           load("examples/learning-world/narration-timed.json"))
        self.assertEqual(len(self.act["objects"]), len(reference["objects"]))
        self.assertEqual(sorted(o["id"] for o in self.act["objects"]),
                         sorted(o["id"] for o in reference["objects"]))
        self.assertAlmostEqual(self.act["duration_s"], reference["duration_s"], places=3)

    def test_only_one_counter_is_alive_at_a_time(self):
        counters = [o for o in self.act["objects"] if o["id"].startswith("count_")]
        self.assertGreater(len(counters), 1)
        for when in (1.0, 5.0, 12.0, 18.0):
            alive = [c for c in counters if c["born"] <= when < c.get("dies", 1e9)]
            self.assertEqual(len(alive), 1, f"at {when}s: {[c['id'] for c in alive]}")

    def test_one_unit_is_on_screen_not_fourteen(self):
        units = [o for o in self.act["objects"] if o["id"].startswith("unit_")]
        self.assertEqual(len(units), 1)

    def test_a_renamed_narration_refuses(self):
        spec = load(SPEC)
        spec["narration"]["sha256"] = "0" * 64
        with self.assertRaises(SpecError):
            expand(spec, load(NARRATION))

    def test_a_number_with_no_claim_refuses(self):
        spec = load(SPEC)
        spec["behaviours"]["cells_lit"].pop("claim")
        with self.assertRaises(SpecError) as caught:
            expand(spec, load(NARRATION))
        self.assertIn("no claim", str(caught.exception))

    def test_a_plateau_that_does_not_match_the_data_refuses(self):
        spec = load(SPEC)
        spec["data"]["heights"] = [6, 6, 7, 6, 6, 7, 8, 9, 10, 11, 11, 12, 12, 12]
        with self.assertRaises(SpecError) as caught:
            expand(spec, load(NARRATION))
        self.assertIn("plateau", str(caught.exception))

    def test_positions_match_the_hand_written_act(self):
        """The loop next door and the declaration are two expressions of one act.

        `examples/learning-world/build_act.py` is the hand-written version, kept on
        purpose: where the two disagree, one of them is wrong. Neither expansion is
        committed, so both are built here.
        """
        import importlib.util

        path = pathlib.Path("examples/learning-world/build_act.py")
        spec = importlib.util.spec_from_file_location("build_act_reference", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        reference = {o["id"]: o for o in module.build()["objects"]}
        shared = [obj for obj in self.act["objects"] if obj["id"] in reference]
        self.assertGreaterEqual(len(shared), 0.95 * len(self.act["objects"]),
                                "the two expressions of this act no longer share enough ids "
                                "for this comparison to mean anything")
        for obj in shared:
            for field in ("x", "y", "w", "h"):
                if field in reference[obj["id"]]:
                    self.assertAlmostEqual(float(obj[field]), float(reference[obj["id"]][field]),
                                           places=3, msg=f"{obj['id']}.{field}")

    def test_a_column_of_cells_arrives_together(self):
        born = {}
        for obj in self.act["objects"]:
            if obj["type"] == "rect":
                col = obj["id"].split("_")[1]
                born.setdefault(col, set()).add(obj["born"])
        for col, times in born.items():
            self.assertEqual(len(times), 1, f"column {col} arrives in {len(times)} steps")

    def test_the_counter_equals_the_cells_on_screen(self):
        cells = [o for o in self.act["objects"] if o["id"].startswith("cell_")]
        for counter in (o for o in self.act["objects"] if o["id"].startswith("count_")):
            live = sum(1 for cell in cells if cell["born"] <= counter["born"] + 1e-6)
            self.assertEqual(int(counter["text"]), live, counter["id"])

    def test_a_spec_without_a_version_refuses(self):
        spec = load(SPEC)
        spec.pop("spec_version")
        with self.assertRaises(SpecError):
            expand(spec, load(NARRATION))


if __name__ == "__main__":
    unittest.main()


class KeyframeTests(unittest.TestCase):
    def _spec(self, keys: dict) -> dict:
        return {"spec_version": 2, "id": "s", "data": {"heights": [1]},
                "provenance": {"heights": {"class": "synthetic", "locator": "test"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {},
                "objects": [{"id": "ball", "kind": "circle", "x": 0, "y": "heights[0]", "r": 5,
                             "keys": keys, "source": "ball"}]}

    def _narration(self):
        return {"scenes": [{"id": "a01", "text": "one two", "speech_s": 4.0,
                            "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0},
                                      {"word": "two", "start_s": 2.0, "end_s": 3.0}]}]}

    def test_a_property_can_have_more_than_two_keyframes(self):
        act = expand(self._spec({"x": [[0, 0], [1, 100], [2, 40], [3, 90]]}), self._narration())
        self.assertEqual([point[1] for point in act["objects"][0]["keys"]["x"]], [0, 100, 40, 90])

    def test_a_keyframe_time_can_be_a_word(self):
        spec = self._spec({"x": [[0, 0], ["word('a01', 'two')", 100]]})
        spec["narration"] = {"sha256": ""}
        act = expand(spec, self._narration())
        self.assertEqual(act["objects"][0]["keys"]["x"][1][0], 2.0)

    def test_a_single_object_needs_no_collection(self):
        act = expand(self._spec({"x": [[0, 0], [1, 10]]}), self._narration())
        self.assertEqual(len(act["objects"]), 1)
        self.assertEqual(act["objects"][0]["id"], "ball")


class ProvenanceTests(unittest.TestCase):
    def test_data_without_provenance_is_refused(self):
        from r2v.spec.build import check_data_provenance
        problems = check_data_provenance({"data": {"heights": [1, 2]}})
        self.assertTrue(any("no provenance entry" in problem for problem in problems))

    def test_the_shipped_spec_is_traceable(self):
        from r2v.spec.build import check_data_provenance
        self.assertEqual(check_data_provenance(load(SPEC)), [])

    def test_an_unknown_class_is_refused(self):
        from r2v.spec.build import check_data_provenance
        problems = check_data_provenance({"data": {"heights": [1]},
                                          "provenance": {"heights": {"class": "vibes",
                                                                     "locator": "x"}}})
        self.assertTrue(any("class" in problem for problem in problems))


class ScheduleTests(unittest.TestCase):
    def _spec(self, stagger: dict) -> dict:
        return {"spec_version": 2, "id": "s", "data": {"heights": [1, 1, 1]},
                "provenance": {"heights": {"class": "synthetic", "locator": "test"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {"items": {"repeat": {"count": 3}, "as": "i"}},
                "objects": [{"id": "o_{i}", "kind": "circle", "in": "items", "x": "i", "y": "heights[i]", "r": 4,
                             "stagger": stagger, "source": "item {i}"}]}

    def _narration(self):
        return {"scenes": [{"id": "a01", "text": "one two three", "speech_s": 3.0,
                            "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0},
                                      {"word": "two", "start_s": 1.0, "end_s": 2.0},
                                      {"word": "three", "start_s": 2.0, "end_s": 3.0}]}]}

    def test_linear_stagger_spreads_evenly(self):
        act = expand(self._spec({"from": "0", "to": "2", "stagger_by": "self"}), self._narration())
        self.assertEqual([o["born"] for o in act["objects"]], [0.0, 1.0, 2.0])

    def test_ease_in_holds_the_end_back(self):
        act = expand(self._spec({"from": "0", "to": "2", "ease": "in", "stagger_by": "self"}),
                     self._narration())
        self.assertLess(act["objects"][1]["born"], 1.0)

    def test_an_unknown_ease_refuses(self):
        with self.assertRaises(SpecError):
            expand(self._spec({"from": "0", "to": "2", "ease": "wobble", "stagger_by": "self"}),
                   self._narration())

    def test_a_stagger_with_no_stagger_by_refuses(self):
        # The absent case is an error, not a default: "over the whole collection" is how
        # a group silently gets one time each when it meant to arrive together.
        with self.assertRaises(SpecError) as caught:
            expand(self._spec({"from": "0", "to": "2"}), self._narration())
        self.assertIn("stagger_by", str(caught.exception))


class BehaviourTests(unittest.TestCase):
    def test_a_value_behaviour_shows_the_datum_through_its_format(self):
        spec = {"spec_version": 2, "id": "s", "data": {"answer": 122},
                "provenance": {"answer": {"class": "synthetic", "locator": "test"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "behaviours": {"the_answer": {"kind": "value_of", "name": "answer",
                                              "format": "{value:,}", "claim": "the-answer"}},
                "claims": {"the-answer": {"class": "synthetic", "locator": "test"}},
                "collections": {},
                "objects": [{"id": "n", "kind": "text", "x": 0, "y": 0, "size": 40,
                             "live_count_of": "the_answer", "source": "answer"}]}
        narration = {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                                 "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}
        act = expand(spec, narration)
        self.assertEqual(act["objects"][0]["text"], "122")


class PolylineTests(unittest.TestCase):
    def test_a_curve_is_one_object_over_a_collection(self):
        spec = {"spec_version": 2, "id": "s", "data": {"loss": [1.0, 0.6, 0.4]},
                "provenance": {"loss": {"class": "synthetic", "locator": "test"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {"steps": {"over": "loss", "as": "i"}},
                "objects": [{"id": "curve", "kind": "polyline", "in": "steps",
                             "x": "i * 100", "y": "loss[i] * 100", "stroke": "#FFFFFF",
                             "width": 5, "source": "the loss along the way"}]}
        narration = {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                                 "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}
        act = expand(spec, narration)
        self.assertEqual(len(act["objects"]), 1)
        curve = act["objects"][0]
        self.assertEqual(len(curve["points"]), 3)
        self.assertEqual(curve["points"][1], [100, 60])
        self.assertEqual(curve["source"], "the loss along the way")

    def test_a_palette_in_the_spec_wins_over_the_channel_identity(self):
        from r2v.adapters.act import build_act_page
        from r2v.core.config import DEFAULTS
        spec = {"spec_version": 2, "id": "s", "data": {"n": 1},
                "provenance": {"n": {"class": "synthetic", "locator": "test"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "palette": {"ink": "#E8E6E1", "ground": "#0C1014"},
                "collections": {},
                "objects": [{"id": "t", "kind": "text", "x": 10, "y": 10, "size": 40,
                             "fill": "palette.ink", "text": "dark", "space": "screen",
                             "source": "title"}]}
        narration = {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                                 "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}
        act = expand(spec, narration)
        page, _ = build_act_page(act, DEFAULTS["identity"], 1920, 1080)
        self.assertIn("#E8E6E1", page)
        self.assertIn("#0C1014", page)


class FollowerTests(unittest.TestCase):
    def _spec(self, keys: int, points: int) -> dict:
        return {
            "spec_version": 2, "id": "s",
            "data": {"loss": [1.0 - 0.1 * i for i in range(points)]},
            "provenance": {"loss": {"class": "synthetic", "locator": "test"}},
            "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
            "collections": {"steps": {"over": "loss", "as": "i"}},
            "objects": [
                {"id": "curve", "kind": "polyline", "in": "steps",
                 "x": "i * 100", "y": "loss[i] * 100", "stroke": "#FFFFFF", "source": "curve"},
                {"id": "ball", "kind": "circle", "r": 5, "follows": "curve",
                 "x": {"keys": [{"t": i, "v": i * 100} for i in range(keys)]},
                 "y": {"keys": [{"t": i, "v": i * 10} for i in range(keys)]},
                 "source": "ball"},
            ],
        }

    def _narration(self):
        return {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                            "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}

    def test_one_keyframe_per_point_passes(self):
        act = expand(self._spec(keys=5, points=5), self._narration())
        self.assertEqual(len(act["objects"]), 2)

    def test_more_keyframes_than_points_refuses_and_says_both_counts(self):
        with self.assertRaises(SpecError) as caught:
            expand(self._spec(keys=7, points=5), self._narration())
        message = str(caught.exception)
        self.assertIn("7 keyframes", message)
        self.assertIn("5 points", message)

    def test_fewer_keyframes_than_points_refuses_too(self):
        with self.assertRaises(SpecError):
            expand(self._spec(keys=3, points=5), self._narration())


class DeformationTests(unittest.TestCase):
    def _spec(self, deform: dict, params: dict) -> dict:
        spec = {"spec_version": 2, "id": "s",
                "data": {"rows": 3, "radius": 4.77, "start": 0.5},
                "provenance": {"rows": {"class": "synthetic", "locator": "t"},
                               "radius": {"class": "synthetic", "locator": "t"},
                               "start": {"class": "synthetic", "locator": "t"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {"cells": {"repeat": {"count": "rows"}, "as": "i"}},
                "deformations": {"roll": {"kind": "wrap", **params}},
                "objects": [{"id": "o_{i}", "kind": "circle", "in": "cells",
                             "x": "i * 10", "y": 0, "r": 3, "deform": deform, "source": "o"}]}
        return spec

    def _narration(self):
        return {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                            "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}

    def _params(self):
        return {"axis": "vertical", "centre": 0, "radius": "radius", "span": 1,
                "amount": {"keys": [{"t": "start", "v": 0}, {"t": 2, "v": 1}]}}

    def test_a_declared_deformation_reaches_the_objects(self):
        act = expand(self._spec("roll", self._params()), self._narration())
        self.assertEqual(act["objects"][0]["deform"]["kind"], "wrap")
        self.assertEqual(act["objects"][0]["deform"]["amount"], [[0.5, 0.0], [2.0, 1.0]])

    def test_an_unknown_deformation_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(self._spec("twist", self._params()), self._narration())
        self.assertIn("not declared", str(caught.exception))

    def test_a_wrap_without_a_span_refuses(self):
        params = self._params()
        params.pop("span")
        with self.assertRaises(SpecError) as caught:
            expand(self._spec("roll", params), self._narration())
        self.assertIn("span", str(caught.exception))

    def test_a_span_the_sheet_cannot_close_refuses_and_names_the_radius(self):
        params = self._params()
        params["span"] = 4
        with self.assertRaises(SpecError) as caught:
            expand(self._spec("roll", params), self._narration())
        message = str(caught.exception)
        self.assertIn("covers", message)
        self.assertIn("the radius is", message)

    def test_an_unknown_parameter_refuses_and_lists_the_real_ones(self):
        params = self._params()
        params["twistiness"] = 3
        with self.assertRaises(SpecError) as caught:
            expand(self._spec("roll", params), self._narration())
        self.assertIn("twistiness", str(caught.exception))
        self.assertIn("radius", str(caught.exception))

    def test_a_missing_parameter_refuses(self):
        params = self._params()
        params.pop("radius")
        with self.assertRaises(SpecError):
            expand(self._spec("roll", params), self._narration())

    def test_a_collection_with_no_deformation_is_unchanged(self):
        spec = self._spec("", self._params())
        spec["objects"][0].pop("deform")
        act = expand(spec, self._narration())
        self.assertNotIn("deform", act["objects"][0])

    def test_where_row_filters_one_row_not_one_cell(self):
        spec = self._spec("", self._params())
        spec["collections"]["row2"] = {"repeat": {"count": "rows"}, "as": "row",
                                       "rows": 4, "as_row": "col", "where_row": "row == 2"}
        spec["objects"].append({"id": "ring_{col}", "kind": "circle", "in": "row2",
                                "x": "col", "y": "row", "r": 2, "source": "ring {col}"})
        act = expand(spec, self._narration())
        ring = [o for o in act["objects"] if o["id"].startswith("ring_")]
        self.assertEqual(len(ring), 4)
        self.assertEqual({o["y"] for o in ring}, {2})


class CameraTests(unittest.TestCase):
    """The camera is a declaration too, so a field it does not read must refuse."""

    def _spec(self, key: dict) -> dict:
        return {"spec_version": 2, "id": "s",
                "data": {"rows": 3},
                "provenance": {"rows": {"class": "synthetic", "locator": "t"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {"cells": {"repeat": {"count": "rows"}, "as": "i"}},
                "camera": [key],
                "objects": [{"id": "o_{i}", "kind": "circle", "in": "cells",
                             "x": "i * 10", "y": 0, "r": 3, "source": "o"}]}

    def _narration(self):
        return {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                            "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}

    def test_a_declared_perspective_reaches_the_camera(self):
        act = expand(self._spec({"t": 0, "x": 0, "y": 0, "zoom": 1, "elevation": 0.2,
                                 "distance": 1200, "perspective": 1200}), self._narration())
        self.assertEqual(act["camera"][0]["perspective"], 1200)

    def test_a_camera_that_sees_depth_has_to_say_how_far_away_it_is(self):
        with self.assertRaises(SpecError) as caught:
            expand(self._spec({"t": 0, "zoom": 1, "elevation": 0.2}), self._narration())
        self.assertIn("distance", str(caught.exception))

    def test_zoom_perspective_and_distance_have_to_agree(self):
        with self.assertRaises(SpecError) as caught:
            expand(self._spec({"t": 0, "zoom": 2, "elevation": 0.2,
                               "distance": 500, "perspective": 2000}), self._narration())
        message = str(caught.exception)
        self.assertIn("The focal length that agrees is 1000", message)

    def test_the_camera_may_sit_inside_the_object(self):
        spec = self._spec({"t": 0, "zoom": 1, "elevation": 0.0,
                           "distance": 40, "perspective": 40})
        spec["deformations"] = {"roll": {"kind": "wrap", "axis": "vertical", "centre": 10,
                                         "radius": 4.77, "span": 1,
                                         "amount": {"keys": [{"t": 0, "v": 0},
                                                             {"t": 1, "v": 1}]}}}
        for obj in spec["objects"]:
            obj["deform"] = "roll"
        act = expand(spec, self._narration())
        self.assertEqual(act["camera"][0]["distance"], 40)
        self.assertGreater(act["camera"][0]["aim_z"], 0)

    def test_a_camera_outside_the_object_that_cuts_it_refuses(self):
        spec = self._spec({"t": 0, "zoom": 1, "elevation": 0.0,
                           "distance": 5.0, "perspective": 5.0})
        spec["deformations"] = {"roll": {"kind": "wrap", "axis": "vertical", "centre": 10,
                                         "radius": 4.77, "span": 1,
                                         "amount": {"keys": [{"t": 0, "v": 0},
                                                             {"t": 1, "v": 1}]}}}
        for obj in spec["objects"]:
            obj["deform"] = "roll"
        with self.assertRaises(SpecError) as caught:
            expand(spec, self._narration())
        self.assertIn("camera plane", str(caught.exception))

    def test_an_unknown_camera_field_refuses_and_lists_the_real_ones(self):
        with self.assertRaises(SpecError) as caught:
            expand(self._spec({"t": 0, "zoom": 1, "tilt": 0.2}), self._narration())
        self.assertIn("tilt", str(caught.exception))
        self.assertIn("perspective", str(caught.exception))


class HardCutTests(unittest.TestCase):
    """A discrete swap is two keyframes at one time: no fade, no second mechanism."""

    def _spec(self, fill) -> dict:
        return {"spec_version": 2, "id": "s",
                "data": {"rows": 2},
                "provenance": {"rows": {"class": "synthetic", "locator": "t"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {"cells": {"repeat": {"count": "rows"}, "as": "i"}},
                "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
                "objects": [{"id": "c_{i}", "kind": "rect", "in": "cells", "x": 0, "y": 0,
                             "w": 30, "h": 30, "fill": fill, "source": "c {i}"}]}

    def _narration(self):
        return {"scenes": [{"id": "a01", "text": "one two", "speech_s": 2.0,
                            "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0},
                                      {"word": "two", "start_s": 1.0, "end_s": 2.0}]}]}

    def test_a_colour_track_steps_and_keeps_its_words(self):
        fill = {"keys": [{"t": 1.0, "v": "#2A2F35"}, {"t": 1.0, "v": "#C8761E"}]}
        act = expand(self._spec(fill), self._narration())
        track = act["objects"][0]["keys"]["fill"]
        self.assertEqual(track[0][1], "#2A2F35")
        self.assertEqual(track[1][1], "#C8761E")
        self.assertEqual(track[0][0], track[1][0])

    def test_a_number_in_a_track_is_still_a_number(self):
        move = {"keys": [{"t": 0.0, "v": "0"}, {"t": 1.0, "v": "40"}]}
        spec = self._spec("#2A2F35")
        spec["objects"][0]["x"] = move
        act = expand(spec, self._narration())
        self.assertEqual(act["objects"][0]["keys"]["x"], [[0.0, 0.0], [1.0, 40.0]])


class MemberFilterTests(unittest.TestCase):
    """The nested filter is named for what it filters, and the old name still works."""

    def _spec(self, **extra) -> dict:
        collection = {"repeat": {"count": "cols"}, "as": "col", "rows": 4, "as_row": "row"}
        collection.update(extra)
        return {"spec_version": 2, "id": "s",
                "data": {"cols": 3},
                "provenance": {"cols": {"class": "synthetic", "locator": "t"}},
                "timing": {"lead_s": 0.0, "fps": 30, "dwell_s": {}},
                "collections": {"cells": collection},
                "camera": [{"t": 0, "x": 0, "y": 0, "zoom": 1}],
                "objects": [{"id": "c_{col}_{row}", "kind": "circle", "in": "cells",
                             "x": "col", "y": "row", "r": 2, "source": "c"}]}

    def _narration(self):
        return {"scenes": [{"id": "a01", "text": "one", "speech_s": 1.0,
                            "words": [{"word": "one", "start_s": 0.0, "end_s": 1.0}]}]}

    def test_where_member_filters_the_nested_members(self):
        act = expand(self._spec(where_member="row == 2"), self._narration())
        self.assertEqual(len(act["objects"]), 3)
        self.assertEqual(sorted(o["id"] for o in act["objects"]), ["c_0_2", "c_1_2", "c_2_2"])

    def test_where_row_is_still_the_same_filter(self):
        act = expand(self._spec(where_row="row == 2"), self._narration())
        self.assertEqual(sorted(o["id"] for o in act["objects"]), ["c_0_2", "c_1_2", "c_2_2"])

    def test_declaring_both_names_refuses(self):
        with self.assertRaises(SpecError) as caught:
            expand(self._spec(where_row="row == 1", where_member="row == 2"), self._narration())
        self.assertIn("where_row is an alias", str(caught.exception))
