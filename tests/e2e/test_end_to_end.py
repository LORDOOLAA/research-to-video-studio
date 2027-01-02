"""End to end: a complete episode through the real command line.

The engine is the mock and the voice is the tone provider, because this test's job
is to prove the wiring — every artifact, every hand-off, compositing, assembly,
the acoustic sync measurement and the QA verdict — in under a minute on a machine
with nothing installed but Python and ffmpeg. The watchable demo in
``examples/birthday-problem`` is the same pipeline with the SVG engine and real
typography; it is slower and is run by hand.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from tests.support import requires_ffmpeg

from r2v import pipeline
from r2v.cli import main
from r2v.core.approvals import record
from r2v.core.project import Project


def approve(root: Path, gate: str) -> None:
    project = Project.open(root)
    record(project, pipeline.open_store(project), gate, "test")

CLAIMS = {
    "paper_id": "test:paper",
    "claims": [
        {"id": "c.one", "statement": "A counted quantity.", "value": 42, "unit": "things",
         "provenance": "reproduced", "reproduction_id": "r1",
         "source_locator": "table 1", "confidence": "high"},
        {"id": "c.two", "statement": "A derived quantity.", "value": "0.5", "unit": "ratio",
         "provenance": "established", "source_locator": "section 3", "confidence": "high"},
    ],
}
ANALYSIS = {
    "paper_id": "test:paper",
    "summary": "A test paper.",
    "sections": [{"heading": "Results", "summary": "Numbers were counted."}],
    "limitations": ["small sample"],
    "reproductions": [{"id": "r1", "what": "count them", "status": "reproduced",
                       "artifact": "tests/e2e/test_end_to_end.py",
                       "code": "count.py",
                       "command": "python3 -m unittest tests.e2e.test_end_to_end",
                       "environment": "python 3.13, ffmpeg 6.1.1",
                       "output": "count.out",
                       "deterministic": True}],
}
SCRIPT = {
    "title": "A small end-to-end episode",
    "thesis": "the pipeline works",
    "scenes": [
        {"id": "s01", "act": 1, "idea": "first idea",
         "narration": "a short first line about the idea", "claim_ids": ["c.one"]},
        {"id": "s02", "act": 2, "idea": "second idea",
         "narration": "a second line that explains the chart", "claim_ids": ["c.two"]},
        {"id": "s03", "act": 3, "idea": "third idea",
         "narration": "a third line to close the scene", "claim_ids": []},
    ],
}
STORYBOARD = {
    "runtime_target_s": 4.5,
    "scenes": [
        {"id": "s01", "script_scene_id": "s01", "duration_s": 1.5, "visual_kind": "text_card",
         "claim_ids": ["c.one"], "must_remain_visible": [],
         "content": {"title": "first idea", "lines": ["a line"]}},
        {"id": "s02", "script_scene_id": "s02", "duration_s": 1.5,
         "visual_kind": "statistical_chart", "claim_ids": ["c.two"],
         # The chart's numbers now have to come from the ledger, so this one draws
         # the claim's own value rather than two arbitrary bars.
         "content": {"title": "a chart", "series": {"labels": ["ratio"], "values": [0.5]}}},
        {"id": "s03", "script_scene_id": "s03", "duration_s": 1.5, "visual_kind": "diagram",
         "claim_ids": [], "content": {"title": "a diagram",
                                      "nodes": [{"id": "n1", "label": "alpha", "x": 0.3, "y": 0.5},
                                                {"id": "n2", "label": "beta", "x": 0.7, "y": 0.5}],
                                      "edges": [{"from": "n1", "to": "n2"}]}},
    ],
}


def prepare(root: Path) -> None:
    """Everything up to and including assembly: the project every QA test starts from."""
    assert main(["init", str(root), "--title", "e2e"]) == 0
    channel_file = root / "channels" / "example" / "channel.json"
    channel_file.parent.mkdir(parents=True)
    channel_file.write_text(json.dumps({
        "channel": "example",
        "engines": {"allow": ["mock"]},
        "video": {"width": 320, "height": 180, "fps": 10},
        "audio": {"provider": "tone", "words_per_second": 6.0},
        "story": {"target_minutes": 0.1, "runtime_tolerance_minutes": 1.0},
        "direction": {"min_scene_s": 0.5},
        "publish": {"min_chapters": 2, "min_chapter_s": 1},
        # The mock engine draws a placeholder bar, so the composition gate
        # would be measuring the placeholder rather than the pipeline.
        "qa": {"composition": False},
    }))

    (root / "count.py").write_text("print(42)\n")
    (root / "count.out").write_text("42\n")
    for stage, payload in (("research", ANALYSIS), ("verify", CLAIMS),
                           ("story", SCRIPT), ("storyboard", STORYBOARD)):
        path = root / f"{stage}.json"
        path.write_text(json.dumps(payload))
        assert main(["--project", str(root), "stage", "submit", stage, str(path)]) == 0
        if stage == "verify":
            approve(root, "claims")
        if stage == "story":
            approve(root, "script")

    project = ["--project", str(root)]
    assert main(project + ["scenes", "build"]) == 0
    assert main(project + ["narrate"]) == 0
    assert main(project + ["render"]) == 0
    assert main(project + ["assemble"]) == 0


@requires_ffmpeg
class EndToEndTests(unittest.TestCase):
    def test_full_pipeline_produces_a_checked_master(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prepare(root)
            project = ["--project", str(root)]
            self.assertEqual(main(project + ["qa"]), 0)

            report = json.loads((root / "artifacts" / "qa-report.json").read_text())["data"]
            self.assertNotEqual(report["verdict"], "fail", report["failures"])
            self.assertLessEqual(report["sync"]["structural"]["worst_ms"], 2.0)
            self.assertIsNotNone(report["sync"]["acoustic"]["worst_ms"])
            self.assertLessEqual(report["sync"]["acoustic"]["worst_ms"], 120)

            timeline = json.loads((root / "artifacts" / "timeline.json").read_text())["data"]
            self.assertEqual(len(timeline["clips"]), 3)
            self.assertTrue(Path(timeline["master"]).exists())

            # Without a person's approval of the video there is no kit.
            self.assertNotEqual(main(project + ["publish-prep"]), 0)
            approve(root, "final")
            self.assertEqual(main(project + ["publish-prep"]), 0)
            publish = json.loads((root / "artifacts" / "publish.json").read_text())["data"]
            self.assertTrue(publish["dry_run"])
            self.assertTrue((root / "media" / "publish" / "master.mp4").exists())


@requires_ffmpeg
class AnUnmeasurablePictureTests(unittest.TestCase):
    """A gate that cannot look must fail the run, not skip and let publishing proceed."""

    def test_a_measurement_that_raises_fails_the_verdict_and_blocks_publish(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prepare(root)
            project = ["--project", str(root)]
            with mock.patch("r2v.modules.qa.picture.profile",
                            side_effect=RuntimeError("ffmpeg died")):
                self.assertNotEqual(main(project + ["qa"]), 0)

            report = json.loads((root / "artifacts" / "qa-report.json").read_text())["data"]
            self.assertEqual(report["verdict"], "fail")
            picture = next(check for check in report["checks"]
                           if check["id"] == "picture.motion")
            self.assertEqual(picture["status"], "fail")
            self.assertIn("could not run", picture["detail"])
            self.assertIn("ffmpeg died", picture["detail"])
            self.assertNotIn("picture.motion", " ".join(report["skips"]))

            # And the failure travels: no approval, no kit.
            self.assertNotEqual(main(project + ["approve", "final", "--by", "test"]), 0)
            self.assertNotEqual(main(project + ["publish-prep"]), 0)
            self.assertFalse((root / "media" / "publish" / "master.mp4").exists(),
                             "a kit was built for a film whose picture was never measured")


if __name__ == "__main__":
    unittest.main()
