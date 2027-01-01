"""Regressions for the defects the second audit found and fixed."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from r2v.adapters.act import ActError, build_act_page, source_hash
from r2v.core.artifacts import ArtifactStore
from r2v.core.config import DEFAULTS
from r2v.modules.research.claims import number_binding
from r2v.pipeline import cross_checks, schemas_dir
from r2v.spec.build import SpecError, evaluate

MARK = "</script><b>MARK</b>"


def _act(**over):
    obj = {"id": "t", "type": "text", "text": "hello", "x": 10, "y": 20, "born": 0,
           "space": "screen", "source": "x", "source_sha256": source_hash("x")}
    obj.update(over)
    return {"duration_s": 1, "objects": [obj]}


class StoryboardGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ArtifactStore(Path(self.tmp.name), schemas_dir())

    def test_an_incomplete_storyboard_is_refused(self):
        store = self.store
        store.read = lambda name: {"scenes": [{"id": "s01", "narration": ""},
                                              {"id": "s02", "narration": ""}]} \
            if name == "script" else {"claims": []}
        store.exists = lambda name: name in ("script", "claims")
        problems = cross_checks("storyboard",
                                {"scenes": [{"id": "s01", "script_scene_id": "s01",
                                             "duration_s": 5}]}, store)
        self.assertTrue(any("no storyboard entry" in p for p in problems), problems)

    def test_an_uncited_number_in_storyboard_content_is_found(self):
        report = number_binding([{"id": "s01", "claim_ids": [], "narration": ""}], {"claims": []},
                                [{"id": "s01", "content": {"title": "99% of rooms"}}])
        self.assertTrue(report["unbound"])


class ActEscapingTests(unittest.TestCase):
    def test_scene_data_cannot_close_the_script_element(self):
        act = _act(text=MARK)
        act["scenes"] = [{"id": "s", "note": MARK}]
        try:
            page, _ = build_act_page(act, DEFAULTS["identity"], 240, 140, strict=False)
        except ActError:
            return  # refusing is also safe
        self.assertNotIn(MARK, page)

    def test_an_attribute_value_with_markup_is_refused(self):
        with self.assertRaises(ActError):
            build_act_page(_act(fill='red"><b>'), DEFAULTS["identity"], 240, 140, strict=False)


class EvaluatorTests(unittest.TestCase):
    def test_python_attributes_are_refused(self):
        for expression in ("(1).__class__", "'a'.upper", "palette.__class__"):
            with self.subTest(expression), self.assertRaises(SpecError):
                evaluate(expression, {"palette": {}})

    def test_dotted_table_keys_still_work(self):
        self.assertEqual(evaluate("palette.ink", {"palette": {"ink": "#000000"}}), "#000000")


if __name__ == "__main__":
    unittest.main()
