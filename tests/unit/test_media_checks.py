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


@requires_ffmpeg
class MotionQualityTests(unittest.TestCase):
    """Smooth movement passes, stepped movement fails, a deliberate hold is not jank."""

    def _moving_clip(self, tmp: Path, name: str, x_expr: str, seconds: float = 2.0) -> dict:
        from r2v.core.media import run
        path = tmp / f"{name}.mp4"
        run(["ffmpeg", "-v", "error", "-y",
             "-f", "lavfi", "-i", f"color=c=0xF4F1EA:s=160x90:r=30:d={seconds}",
             "-f", "lavfi", "-i", f"color=c=0xC2452D:s=24x40:r=30:d={seconds}",
             "-filter_complex", f"[0:v][1:v]overlay=x='{x_expr}':y=25:eval=frame:shortest=1",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])
        return {"scene_id": name, "clip": str(path), "duration_s": seconds}

    def test_a_smoothly_moving_clip_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = self._moving_clip(Path(tmp), "smooth", "t*60")
            result = media_checks.motion_quality([clip])
            self.assertEqual(result["status"], "pass", result["detail"])

    def test_a_stepped_clip_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            # The bar only moves four times a second: flat runs broken by jumps.
            clip = self._moving_clip(Path(tmp), "stepped", "floor(t*4)/4*80")
            result = media_checks.motion_quality([clip])
            self.assertEqual(result["status"], "fail", result["detail"])
            self.assertIn("flat-then-jump", result["detail"])

    def test_a_deliberate_hold_is_not_jank(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Moves, then stops and stays stopped: the reveal logic holds on purpose.
            clip = self._moving_clip(Path(tmp), "hold", "min(t,0.4)*120", seconds=2.0)
            result = media_checks.motion_quality([clip])
            self.assertEqual(result["status"], "pass", result["detail"])

    def test_a_static_clip_is_reported_as_a_hold(self):
        with tempfile.TemporaryDirectory() as tmp:
            from r2v.core.media import run
            path = Path(tmp) / "static.mp4"
            run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                 "color=c=0x808080:s=160x90:r=30:d=1", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", str(path)])
            result = media_checks.motion_quality([{"scene_id": "static", "clip": str(path),
                                                   "duration_s": 1.0}])
            self.assertEqual(result["status"], "pass")
            self.assertIn("deliberate holds: static", result["detail"])

    def test_a_hold_that_resumes_smoothly_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Moves, holds for a beat, then carries on at the same speed: the
            # pause is deliberate, the resume is not a jump.
            clip = self._moving_clip(Path(tmp), "resume",
                                     "if(lt(t,0.5),t*60,if(lt(t,1.2),30,(t-0.7)*60))",
                                     seconds=2.0)
            result = media_checks.motion_quality([clip])
            self.assertEqual(result["status"], "pass", result["detail"])

    def test_a_hold_is_measured_not_guessed(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = self._moving_clip(Path(tmp), "hold2", "min(t,0.4)*120", seconds=2.0)
            analysis = media_checks.analyse_motion(media_checks._frame_diffs(clip["clip"]), 30.0)
            self.assertGreaterEqual(analysis["longest_still_s"], 1.4)
            self.assertGreater(analysis["still_fraction"], 0.5)


@requires_ffmpeg
class MotionPacingTests(unittest.TestCase):
    """A hold is fine; a six-second hold, or a quarter of the scene frozen, is not."""

    def _clip(self, tmp: Path, name: str, expr: str, seconds: float, fps: int = 30) -> dict:
        from r2v.core.media import run
        path = tmp / f"{name}.mp4"
        run(["ffmpeg", "-v", "error", "-y",
             "-f", "lavfi", "-i", f"color=c=0xF4F1EA:s=160x90:r={fps}:d={seconds}",
             "-f", "lavfi", "-i", f"color=c=0xC2452D:s=24x40:r={fps}:d={seconds}",
             "-filter_complex", f"[0:v][1:v]overlay=x='{expr}':y=25:eval=frame:shortest=1",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])
        return {"scene_id": name, "clip": str(path), "duration_s": seconds}

    def test_a_lively_clip_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = self._clip(Path(tmp), "lively", "t*50", 2.0)
            result = media_checks.motion_pacing([clip])
            self.assertEqual(result["status"], "pass", result["detail"])

    def test_a_long_hold_fails_even_though_it_is_smooth(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Smooth for half a second, then frozen for three: no jank, no liveliness.
            clip = self._clip(Path(tmp), "frozen", "min(t,0.5)*60", 3.5)
            pacing = media_checks.motion_pacing([clip])
            self.assertEqual(pacing["status"], "fail", pacing["detail"])
            self.assertIn("holds one frame for", pacing["detail"])
            jank = media_checks.motion_quality([clip])
            self.assertEqual(jank["status"], "pass", jank["detail"])

    def test_a_short_hold_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Moves, rests for half a second, moves on: a beat between ideas.
            clip = self._clip(Path(tmp), "beat",
                              "if(lt(t,0.9),t*60,if(lt(t,1.4),54,(t-0.5)*60))", 3.0)
            result = media_checks.motion_pacing([clip])
            self.assertEqual(result["status"], "pass", result["detail"])

    def test_stuttering_short_holds_still_fail_on_the_share(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Moves every third frame: no hold is long, but two thirds of the
            # frames are identical, which is the slides-not-animation failure.
            clip = self._clip(Path(tmp), "stutter", "floor(t*10)/10*60", 3.0)
            result = media_checks.motion_pacing([clip])
            self.assertEqual(result["status"], "fail", result["detail"])
            self.assertIn("identical frames", result["detail"])


@requires_ffmpeg
class CompositionTests(unittest.TestCase):
    """A frame with a subject and room around it passes; a caption in a void does not."""

    GROUND = "0xF4F1EA"
    INK = "0x1B1B19"

    def _clip(self, tmp: Path, name: str, filters: str) -> dict:
        from r2v.core.media import run
        path = tmp / f"{name}.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
             f"color=c={self.GROUND}:s=1920x1080:r=30:d=1",
             "-vf", filters, "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)])
        return {"scene_id": name, "clip": str(path), "duration_s": 1.0}

    def test_a_composed_frame_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            bars = ",".join(
                f"drawbox=x={200 + 180 * i}:y={200 + 120 * (i % 4)}:w=400:h=80"
                f":color={self.INK}:t=fill"
                for i in range(9))
            clip = self._clip(Path(tmp), "composed",
                              f"drawbox=x=120:y=120:w=1200:h=700:color={self.INK}:t=6,"
                              f"{bars},drawbox=x=1500:y=850:w=200:h=60:color={self.INK}:t=fill")
            result = media_checks.composition([clip], "#F4F1EA", samples=3)
            self.assertEqual(result["status"], "pass", result["detail"])

    def test_a_caption_in_a_void_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip = self._clip(Path(tmp), "void",
                              f"drawbox=x=140:y=180:w=300:h=24:color={self.INK}:t=fill")
            result = media_checks.composition([clip], "#F4F1EA", samples=3)
            self.assertEqual(result["status"], "fail", result["detail"])
            self.assertIn("quadrants", result["detail"])

    def test_ink_that_never_leaves_the_top_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            top = ",".join(
                f"drawbox=x={150 + 200 * i}:y=100:w=160:h=90:color={self.INK}:t=fill"
                for i in range(6))
            clip = self._clip(Path(tmp), "top", top)
            result = media_checks.composition([clip], "#F4F1EA", samples=3)
            self.assertEqual(result["status"], "fail", result["detail"])
            self.assertIn("quadrants", result["detail"])
