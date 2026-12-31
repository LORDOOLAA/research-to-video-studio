"""The declaration is committed; the expansion is not.

An expanded act is derivable from its spec and its narration, so the repository holds
the spec, the narration and the digest of the expansion. These tests are what keeps the
digest honest: if a spec or a narration changes, the expansion changes and the check
says so instead of a copy in the tree quietly disagreeing with its own declaration.
"""
from __future__ import annotations

import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "specs" / "manifest.json"


def _entries() -> list[dict]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))["entries"]


class ManifestTests(unittest.TestCase):
    def test_every_declared_act_expands_to_its_recorded_digest(self):
        import sys

        sys.path.insert(0, str(ROOT / "tools"))
        import expand_specs  # noqa: PLC0415

        problems = expand_specs.check()
        self.assertEqual(problems, [], "\n".join(problems))

    def test_no_expansion_is_committed(self):
        present = [entry["act"] for entry in _entries()
                   if list((ROOT / "examples").rglob(entry["act"]))]
        self.assertEqual(present, [],
                         f"these are generated from their spec and should not be committed: {present}")

    def test_every_entry_names_files_that_exist(self):
        for entry in _entries():
            self.assertTrue((ROOT / entry["spec"]).exists(), entry["spec"])
            self.assertTrue((ROOT / entry["narration"]).exists(), entry["narration"])
