"""The pre-flight check refuses a bundle that deletes something it did not declare.

Every process failure that cost a night here was checkable in one command: a bundle that
was never attached, one based on a commit nobody else had, one whose diff deleted a
colleague's work. This is the check, and these are the tests that keep it honest.
"""
from __future__ import annotations

import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "tools" / "check_bundle.py"


@unittest.skipUnless(shutil.which("git"), "needs git")
class CheckBundleTests(unittest.TestCase):
    def setUp(self):
        self.dir = pathlib.Path(tempfile.mkdtemp())
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "t")
        (self.dir / "keep.txt").write_text("one\n")
        (self.dir / "gone.txt").write_text("two\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "first")
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args: str) -> str:
        result = subprocess.run(["git", *args], cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_a_range_that_only_adds_is_clean(self):
        (self.dir / "new.txt").write_text("three\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "add a file")
        result = subprocess.run([sys.executable, str(SCRIPT), "--range", f"{self.base}..HEAD"],
                                cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("no deletions", result.stdout)

    def test_a_range_that_deletes_refuses_and_names_the_file(self):
        (self.dir / "gone.txt").unlink()
        self.git("add", "-A")
        self.git("commit", "-qm", "delete a file")
        result = subprocess.run([sys.executable, str(SCRIPT), "--range", f"{self.base}..HEAD"],
                                cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("gone.txt", result.stdout)
        self.assertIn("REFUSED", result.stdout)

    def test_an_allowed_deletion_is_reported_as_allowed(self):
        (self.dir / "gone.txt").unlink()
        self.git("add", "-A")
        self.git("commit", "-qm", "delete a file on purpose")
        result = subprocess.run([sys.executable, str(SCRIPT), "--range", f"{self.base}..HEAD",
                                 "--allow", "gone.txt"],
                                cwd=self.dir, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("allowed", result.stdout)
        self.assertIn("every deletion is named and allowed", result.stdout)
