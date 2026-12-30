"""The pixel and sample checks, tested with data rather than with a renderer."""
from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

from tests.support import config, requires_ffmpeg

from r2v.core.media import write_wav
from r2v.modules.qa import media_checks


class LumaTests(unittest.TestCase):
    def test_hex_luma_orders_dark_and_light(self):
        self.assertLess(media_checks._hex_luma("#0E1116"), media_checks._hex_luma("#F4F1EA"))
        self.assertAlmostEqual(media_checks._hex_luma("#FFFFFF"), 255.0, places=1)


class ChapterTests(unittest.TestCase):
    def _publish(self, starts):
        return {"chapters": [{"start_s": start, "title": f"c{i}"}
                             for i, start in enumerate(starts)]}

    def test_passes_when_chapters_match_the_file(self):
        result = media_checks.chapters(self._publish([0, 20, 40]), 60.0)
        self.assertEqual(result["status"], "pass")

    def test_fails_when_the_first_chapter_is_not_at_zero(self):
        self.assertEqual(media_checks.chapters(self._publish([2, 20, 40]), 60.0)["status"], "fail")

    def test_fails_when_a_chapter_is_past_the_end(self):
        self.assertEqual(media_checks.chapters(self._publish([0, 20, 70]), 60.0)["status"], "fail")

    def test_fails_when_chapters_are_out_of_order(self):
        self.assertEqual(media_checks.chapters(self._publish([0, 40, 20]), 60.0)["status"], "fail")

    def test_skips_without_a_kit(self):
        self.assertEqual(media_checks.chapters(None, 60.0)["status"], "skip")


class AudioLevelTests(unittest.TestCase):
    def _segment(self, tmp: Path, name: str, amplitude: float, seconds: float = 0.5) -> dict:
        path = tmp / f"{name}.wav"
        samples = [amplitude * math.sin(2 * math.pi * 440 * i / 8000) for i in range(int(8000 * seconds))]
        write_wav(path, samples, 8000)
        return {"id": name, "path": str(path), "duration_s": seconds}

    def test_skips_when_narration_is_silent_by_design(self):
        result = media_checks.audio_levels({"segments": []}, silent=True)
        self.assertEqual(result["status"], "skip")

    def test_passes_for_a_reasonable_level(self):
        with tempfile.TemporaryDirectory() as tmp:
            narration = {"segments": [self._segment(Path(tmp), "s01", 0.4)]}
            self.assertEqual(media_checks.audio_levels(narration, silent=False)["status"], "pass")

    def test_fails_on_a_clipped_segment(self):
        with tempfile.TemporaryDirectory() as tmp:
            narration = {"segments": [self._segment(Path(tmp), "s01", 1.0)]}
            result = media_checks.audio_levels(narration, silent=False)
            self.assertEqual(result["status"], "fail")
            self.assertIn("ceiling", result["detail"])

    def test_fails_on_a_silent_segment_when_a_voice_was_expected(self):
        with tempfile.TemporaryDirectory() as tmp:
            narration = {"segments": [self._segment(Path(tmp), "s01", 0.0)]}
            result = media_checks.audio_levels(narration, silent=False)
            self.assertEqual(result["status"], "fail")


@requires_ffmpeg
class RenderedClipTests(unittest.TestCase):
    """Black frames, frozen runs and cuts, on real encoded clips."""

    def _clip(self, tmp: Path, name: str, source: str, seconds: float = 1.0) -> dict:
        from r2v.core.media import run
        path = tmp / f"{name}.mp4"
        # `color` and `testsrc` take different option names; spelling them out here
        # keeps the fixture honest instead of papering over a parse error.
        if source.startswith("color="):
            lavfi = f"{source}:s=160x90:r=10:d={seconds}"
        else:
            lavfi = f"testsrc=size=160x90:rate=10:duration={seconds}"
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", lavfi,
             "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])
        return {"scene_id": name, "clip": str(path), "duration_s": seconds}

    def test_black_frames_are_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = [self._clip(Path(tmp), "black", "color=c=black")]
            result = media_checks.black_frames(timeline, "#F4F1EA")
            self.assertEqual(result["status"], "fail")

    def test_a_dark_ground_is_not_a_black_frame(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = [self._clip(Path(tmp), "dark", "color=c=0x0E1116")]
            result = media_checks.black_frames(timeline, "#0E1116")
            self.assertEqual(result["status"], "pass")

    def test_a_frozen_clip_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = [self._clip(Path(tmp), "frozen", "color=c=0x808080")]
            result = media_checks.duplicate_frames(timeline, samples=8)
            self.assertEqual(result["status"], "fail")

    def test_a_moving_clip_is_not_flagged(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = [self._clip(Path(tmp), "moving", "testsrc")]
            result = media_checks.duplicate_frames(timeline, samples=8)
            self.assertEqual(result["status"], "pass")

    def test_a_cut_from_a_black_frame_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            timeline = [self._clip(tmp_path, "normal", "testsrc"),
                        self._clip(tmp_path, "black", "color=c=black")]
            result = media_checks.transitions(timeline, "#F4F1EA")
            self.assertEqual(result["status"], "fail")


if __name__ == "__main__":
    unittest.main()
