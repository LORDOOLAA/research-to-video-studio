"""The measurement tool has to measure, on a size small enough for the suite.

The number in the docs is the tool's number, so the tool is tested rather than trusted:
it runs both interpolators on the same spec and the previous one has to be slower, which
is the only claim the docs make.
"""
from __future__ import annotations

import importlib.util
import pathlib
import unittest

TOOL = pathlib.Path(__file__).resolve().parents[2] / "tools" / "measure_expand.py"


def _load():
    spec = importlib.util.spec_from_file_location("measure_expand", TOOL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TheMeasurementTests(unittest.TestCase):
    def test_both_interpolators_are_measured_on_one_spec(self):
        tool = _load()
        found = tool.measure(14)
        self.assertEqual(found["objects"], 14 * 14)
        self.assertGreater(found["before_s"], found["now_s"],
                           f"the previous interpolator was not slower: {found}")

    def test_the_grid_spec_is_a_grid(self):
        tool = _load()
        spec = tool.grid_spec(4)
        self.assertEqual(len(spec["data"]["w"]), 16)
        self.assertEqual(spec["objects"][0]["id"], "cell_{k}")


if __name__ == "__main__":
    unittest.main()
