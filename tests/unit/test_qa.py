"""QA checks that can be tested without rendering anything."""
from __future__ import annotations

import unittest

from r2v.modules.qa import checks


class VisibilityTests(unittest.TestCase):
    def _scenes(self, required):
        return {"scenes": [{"id": "s01", "visual": {"kind": "text_card",
                                                    "content": {},
                                                    "must_remain_visible": required}}]}

    def test_passes_when_every_required_label_was_drawn(self):
        result = checks.visible_labels(self._scenes(["253 pairs"]),
                                       {"s01": {"elements": [{"label": "253 pairs"}]}})
        self.assertEqual(result["status"], "pass")

    def test_fails_when_a_required_label_is_missing(self):
        result = checks.visible_labels(self._scenes(["253 pairs"]),
                                       {"s01": {"elements": [{"label": "something else"}]}})
        self.assertEqual(result["status"], "fail")

    def test_skips_when_nothing_was_required(self):
        result = checks.visible_labels(self._scenes([]), {})
        self.assertEqual(result["status"], "skip")


class TypographyTests(unittest.TestCase):
    def test_detects_drift_between_scenes(self):
        scenes = {"scenes": [{"constraints": {"min_font_px": 24}},
                             {"constraints": {"min_font_px": 18}}]}
        self.assertEqual(checks.typography(scenes, 24)["status"], "fail")

    def test_detects_type_below_the_floor(self):
        scenes = {"scenes": [{"constraints": {"min_font_px": 18}}]}
        self.assertEqual(checks.typography(scenes, 24)["status"], "fail")

    def test_passes_one_consistent_size(self):
        scenes = {"scenes": [{"constraints": {"min_font_px": 24}},
                             {"constraints": {"min_font_px": 24}}]}
        self.assertEqual(checks.typography(scenes, 24)["status"], "pass")


if __name__ == "__main__":
    unittest.main()
