"""The submission gate: a packet that does not meet its contract is refused.

These are the tests that make the three prompt-driven stages honest. The framework
does not analyse the paper, so it must at least refuse a packet that pretends to
have analysed one badly.
"""
from __future__ import annotations

import json
import unittest

from tests.support import TempProject

from r2v.core.errors import StageError
from r2v.pipeline import submit


class SubmitGateTests(unittest.TestCase):
    def _submit(self, project_dir, store, stage, payload):
        path = project_dir / f"{stage}.json"
        path.write_text(json.dumps(payload))
        return submit(None, store, stage, path) if False else path

    def test_analysis_without_limitations_is_refused(self):
        with TempProject() as tmp:
            payload = {"paper_id": "p", "summary": "s",
                       "sections": [{"heading": "h", "summary": "x"}], "limitations": []}
            path = tmp.root / "analysis.json"
            path.write_text(json.dumps(payload))
            with self.assertRaises(StageError) as caught:
                submit(tmp.project, tmp.store, "research", path)
            self.assertIn("limitations", str(caught.exception))
            self.assertFalse(tmp.store.exists("analysis"))

    def test_claim_pointing_at_a_missing_reproduction_is_refused(self):
        with TempProject() as tmp:
            analysis = {"paper_id": "p", "summary": "s", "limitations": ["l"],
                        "sections": [{"heading": "h", "summary": "x"}],
                        "reproductions": [{"id": "r1", "what": "w", "status": "attempted",
                                           "code": "count.py", "command": "python3 count.py", "environment": "python 3.13", "output": "365", "deterministic": True}]}
            path = tmp.root / "analysis.json"
            path.write_text(json.dumps(analysis))
            (path.parent / "count.py").write_text("print(1)\n")
            submit(tmp.project, tmp.store, "research", path)

            claims = {"paper_id": "p", "claims": [
                {"id": "c1", "statement": "s", "value": 1, "provenance": "reproduced",
                 "reproduction_id": "r1", "source_locator": "table 1"}]}
            path = tmp.root / "claims.json"
            path.write_text(json.dumps(claims))
            with self.assertRaises(StageError) as caught:
                submit(tmp.project, tmp.store, "verify", path)
            self.assertIn("does not support", str(caught.exception))
            self.assertFalse(tmp.store.exists("claims"))

    def test_script_asserting_an_unknown_claim_is_refused(self):
        with TempProject() as tmp:
            ledger = {"paper_id": "p", "claims": [
                {"id": "c1", "statement": "s", "value": 1, "provenance": "established",
                 "source_locator": "p1"}]}
            path = tmp.root / "claims.json"
            path.write_text(json.dumps(ledger))
            submit(tmp.project, tmp.store, "verify", path)

            script = {"scenes": [{"id": "s01", "idea": "i", "narration": "n",
                                  "claim_ids": ["c9"]}]}
            path = tmp.root / "script.json"
            path.write_text(json.dumps(script))
            with self.assertRaises(StageError) as caught:
                submit(tmp.project, tmp.store, "story", path)
            self.assertIn("c9", str(caught.exception))

    def test_a_valid_packet_is_stored(self):
        with TempProject() as tmp:
            payload = {"paper_id": "p", "summary": "s", "limitations": ["l"],
                       "sections": [{"heading": "h", "summary": "x"}]}
            path = tmp.root / "analysis.json"
            path.write_text(json.dumps(payload))
            written = submit(tmp.project, tmp.store, "research", path)
            self.assertTrue(written.exists())
            self.assertEqual(tmp.store.read("analysis")["paper_id"], "p")


if __name__ == "__main__":
    unittest.main()
