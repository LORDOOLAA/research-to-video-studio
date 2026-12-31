"""A spec is a declaration: collections, bindings, derived forms, and no code."""
from __future__ import annotations

import unittest

from r2v.core.util import read_json
from r2v.spec.build import SpecError, evaluate, expand, is_binding, load

SPEC = "specs/learning-world.spec.json"
NARRATION = "examples/learning-world/narration-timed.json"
REFERENCE = "examples/learning-world/act-learning.json"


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
        reference = read_json(REFERENCE)
        self.assertEqual(len(self.act["objects"]), len(reference["objects"]))
        self.assertEqual(sorted(o["id"] for o in self.act["objects"]),
                         sorted(o["id"] for o in reference["objects"]))
        self.assertAlmostEqual(self.act["duration_s"], reference["duration_s"], places=3)

    def test_positions_match_the_reference(self):
        reference = {o["id"]: o for o in read_json(REFERENCE)["objects"]}
        for obj in self.act["objects"]:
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
