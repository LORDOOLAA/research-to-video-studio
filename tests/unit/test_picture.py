"""The finished-picture gate, measured on clips whose answer is known.

Two clips are generated for the test: one black frame for four seconds, and one moving
test pattern for four seconds. The gate has to fail the first and pass the second, or it
is not measuring the picture. The floor is the config value the channel ships with.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from r2v.modules.qa import picture

NEEDS = shutil.which("ffmpeg")


def _clip(directory: Path, name: str, source: str) -> Path:
    path = directory / name
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", source,
                    "-pix_fmt", "yuv420p", str(path)], check=True)
    return path


@unittest.skipUnless(NEEDS, "needs ffmpeg")
class TheGateMeasuresThePictureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp())
        cls.still = _clip(cls.dir, "still.mp4", "color=c=black:s=320x180:d=4:r=30")
        cls.moving = _clip(cls.dir, "moving.mp4", "testsrc2=s=320x180:d=4:r=30")

    def test_a_still_clip_has_no_changing_frames(self):
        found = picture.profile(self.still)
        self.assertEqual(found["frames_changing_pct"], 0.0)
        self.assertEqual(found["blank_total_s"], 4.0)

    def test_a_moving_clip_changes_in_every_frame(self):
        found = picture.profile(self.moving)
        self.assertEqual(found["frames_changing_pct"], 100.0)
        self.assertGreater(found["mean_changed_pct"], 1.0)

    def test_the_floor_fails_the_still_clip_and_passes_the_moving_one(self):
        self.assertEqual(picture.gate(picture.profile(self.still), 2.5)["status"], "warn")
        self.assertEqual(picture.gate(picture.profile(self.moving), 2.5)["status"], "pass")

    def test_the_warning_says_what_it_measured_and_what_to_do(self):
        check = picture.gate(picture.profile(self.still), 2.5)
        self.assertIn("dead time", check["detail"])
        self.assertIn("qa.picture_override", check["detail"])
        self.assertEqual(check["metric"], 0.0)
        self.assertEqual(check["limit"], 2.5)

    def test_an_override_with_a_reason_passes_and_keeps_the_number(self):
        check = picture.gate(picture.profile(self.still), 2.5,
                             "the hold after the result is deliberate")
        self.assertEqual(check["status"], "pass")
        self.assertIn("overridden: the hold after the result is deliberate", check["detail"])
        self.assertEqual(check["metric"], 0.0)

    def test_a_measurement_that_could_not_run_is_a_skip_not_a_pass(self):
        self.assertEqual(picture.gate({"error": "no ffmpeg"}, 2.5)["status"], "skip")

    def test_either_reported_number_can_carry_the_floor(self):
        found = {"frames_changing_pct": 1.18, "mean_changed_pct": 3.9, "longest_still_s": 4.0}
        self.assertEqual(picture.gate(found, 2.5)["status"], "warn")
        self.assertEqual(picture.gate(found, 2.5)["metric"], 1.18)
        self.assertEqual(picture.gate(found, 2.5, metric="area")["status"], "pass")
        self.assertEqual(picture.gate(found, 2.5, metric="area")["metric"], 3.9)

    def test_the_diagnostics_are_reported(self):
        found = picture.profile(self.still)
        for key in ("longest_still_s", "still_runs_over_2s", "one_frame_spikes",
                    "blank_total_s", "blank_runs", "measure"):
            self.assertIn(key, found)


if __name__ == "__main__":
    unittest.main()
