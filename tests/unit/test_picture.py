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
        cls.still = _clip(cls.dir, "still.mp4", "color=c=black:s=320x180:d=14:r=30")
        cls.moving = _clip(cls.dir, "moving.mp4", "testsrc2=s=320x180:d=4:r=30")

    def test_a_still_clip_has_no_changing_frames(self):
        found = picture.profile(self.still)
        self.assertEqual(found["frames_changing_pct"], 0.0)
        self.assertEqual(found["blank_total_s"], 14.0)

    def test_a_moving_clip_changes_in_every_frame(self):
        found = picture.profile(self.moving)
        self.assertEqual(found["frames_changing_pct"], 100.0)
        self.assertGreater(found["mean_changed_pct"], 1.0)

    def test_the_gate_fails_the_still_clip_and_passes_the_moving_one(self):
        self.assertEqual(picture.gate(picture.profile(self.still), 10.0, 2.5)["status"], "warn")
        self.assertEqual(picture.gate(picture.profile(self.moving), 10.0, 2.5)["status"], "pass")

    def test_the_three_worst_still_runs_are_listed_with_their_times(self):
        found = picture.profile(self.still)
        runs = found["worst_still_runs"]
        self.assertTrue(runs)
        self.assertEqual(runs[0]["start_s"], 0.0)
        self.assertAlmostEqual(runs[0]["end_s"], 14.0, places=1)
        self.assertAlmostEqual(runs[0]["for_s"], 14.0, places=1)

    def test_a_hole_fails_even_when_the_share_clears_its_floor(self):
        # a film that moves a great deal and still holds one long hole: the gate is the
        # hole, and the share is only the companion
        found = {"longest_still_s": 15.0, "frames_changing_pct": 9.0, "mean_changed_pct": 1.2,
                 "worst_still_runs": [{"start_s": 30.0, "end_s": 45.0, "for_s": 15.0}]}
        check = picture.gate(found, 10.0, 2.5)
        self.assertEqual(check["status"], "warn")
        self.assertIn("30.0s to 45.0s", check["detail"])
        self.assertIn("9.0% against a 2.5% floor", check["detail"])

    def test_a_low_share_does_not_fail_a_film_without_a_hole(self):
        found = {"longest_still_s": 4.0, "frames_changing_pct": 1.0, "mean_changed_pct": 0.1,
                 "worst_still_runs": []}
        check = picture.gate(found, 10.0, 2.5)
        self.assertEqual(check["status"], "pass")
        self.assertIn("1.0% against a 2.5% floor", check["detail"])

    def test_the_warning_says_what_it_measured_and_what_to_do(self):
        check = picture.gate(picture.profile(self.still), 10.0, 2.5)
        self.assertIn("holds a hole", check["detail"])
        self.assertIn("qa.picture_override", check["detail"])
        self.assertAlmostEqual(check["metric"], 14.0, places=1)
        self.assertEqual(check["limit"], 10.0)
        self.assertEqual(check["unit"], "s still")

    def test_an_override_with_a_reason_passes_and_keeps_the_number(self):
        check = picture.gate(picture.profile(self.still), 10.0, 2.5,
                             "the hold after the result is deliberate")
        self.assertEqual(check["status"], "pass")
        self.assertIn("overridden: the hold after the result is deliberate", check["detail"])
        self.assertAlmostEqual(check["metric"], 14.0, places=1)

    def test_a_measurement_that_could_not_run_is_a_fail_and_says_so(self):
        check = picture.gate({"error": "no ffmpeg"}, 10.0, 2.5)
        self.assertEqual(check["status"], "fail")
        self.assertIn("could not run", check["detail"])
        self.assertIn("not a finding that the picture is fine", check["detail"])

    def test_a_render_with_no_frames_fails_too(self):
        self.assertEqual(picture.gate({"frame_pairs": 0}, 10.0, 2.5)["status"], "fail")

    def test_the_diagnostics_are_reported(self):
        found = picture.profile(self.still)
        for key in ("longest_still_s", "still_runs_over_2s", "one_frame_spikes",
                    "blank_total_s", "blank_runs", "measure"):
            self.assertIn(key, found)


if __name__ == "__main__":
    unittest.main()
