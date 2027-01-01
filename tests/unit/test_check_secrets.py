"""The secret scan's one exemption, and the checks it must not exempt.

vendor/ is third-party code committed whole, so its files quote other people's
home directories. That one pattern is ignored there. Every credential pattern
still runs inside vendor/, and a home path anywhere else is still a finding.

The samples below are assembled from pieces so that this file does not itself
match the patterns it is testing; the scan allows only its own script.
"""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_secrets.py"
HOME = "/home/" + "ada/.local"
USERS = "/Users/" + "ada"


def load():
    spec = importlib.util.spec_from_file_location("check_secrets_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class VendorExemptionTests(unittest.TestCase):
    def _scan(self, files):
        module = load()
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            for relative, text in files.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text)
            return [(label, relative) for relative, _, label, _ in module.scan(root)]

    def test_a_home_path_inside_vendor_is_not_a_finding(self):
        self.assertEqual(self._scan({"vendor/thing/README.md": f"in {HOME}\n"}), [])

    def test_a_users_path_inside_a_vendored_script_is_not_a_finding(self):
        self.assertEqual(
            self._scan({"vendor/thing/scripts/setup.py": f"HOME = {USERS!r}\n"}), [])

    def test_a_home_path_outside_vendor_is_still_a_finding(self):
        hits = self._scan({"docs/notes.md": f"in {HOME}\n"})
        self.assertEqual([label for label, _ in hits], ["absolute home path"])

    def test_every_credential_pattern_still_runs_inside_vendor(self):
        samples = {
            "private key block": "-----BEGIN RSA " + "PRIVATE KEY-----",
            "github token": "ghp_" + "a" * 30,
            "openai-style key": "sk-" + "b" * 30,
            "aws access key": "AKIA" + "C" * 16,
            "google api key": "AIza" + "d" * 33,
            "slack token": "xoxb-" + "1234567890",
        }
        for expected, text in samples.items():
            hits = self._scan({"vendor/thing/config.py": text + "\n"})
            self.assertEqual([label for label, _ in hits], [expected], text)

    def test_the_scan_still_allows_itself(self):
        self.assertEqual(
            self._scan({"scripts/check_secrets.py": "ghp_" + "a" * 30 + "\n"}), [])


if __name__ == "__main__":
    unittest.main()
