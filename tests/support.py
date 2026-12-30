"""Shared test helpers: paths, a project factory, and ffmpeg detection."""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from r2v.core.config import Config  # noqa: E402
from r2v.core.project import Project  # noqa: E402
from r2v.pipeline import open_store  # noqa: E402

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
HAS_NODE = bool(shutil.which("node"))
HAS_CHROME = bool(shutil.which("google-chrome") or shutil.which("chromium")
                  or shutil.which("chromium-browser") or shutil.which("chrome")
                  or os.environ.get("R2V_CHROME"))


def config(channel: str = "example", **overrides) -> Config:
    return Config.load(channel=channel, root=REPO, overrides=overrides or None)


def load_example(name: str) -> dict:
    return json.loads((REPO / "examples" / "birthday-problem" / f"{name}.json").read_text())


class TempProject:
    """A project in a temporary directory that cleans itself up."""

    def __enter__(self):
        self._dir = tempfile.TemporaryDirectory()
        self.root = Path(self._dir.name)
        self.project = Project.init(self.root, channel="example", title="test episode")
        self.store = open_store(self.project)
        return self

    def __exit__(self, *exc):
        self._dir.cleanup()


def requires_ffmpeg(test):
    return unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe not available")(test)
