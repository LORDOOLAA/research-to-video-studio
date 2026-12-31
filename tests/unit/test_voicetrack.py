"""A voice is placed by scene and measured, and an overrun refuses."""
from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from r2v.adapters.clock import build_clock, find_word
from r2v.adapters.voicetrack import VoiceError, clock_from_voice, place_voice
from r2v.core.media import wav_duration, write_wav
from r2v.core.util import read_json

HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

ACT = {
    "id": "a", "duration_s": 30.0,
    "scenes": [{"id": "a01", "start_s": 0.0, "end_s": 10.0},
               {"id": "a02", "start_s": 10.0, "end_s": 20.0},
               {"id": "a03", "start_s": 20.0, "end_s": 30.0}],
    "camera": [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
    "objects": [],
}
NARRATION = {"scenes": [
    {"id": "a01", "text": "Every cell here is one setting."},
    {"id": "a02", "text": "Then the frontier starts to move."},
    {"id": "a03", "text": "And the edge was the curve."},
]}


def _tone(path: Path, seconds: float) -> Path:
    write_wav(path, [0.2] * int(8000 * seconds), 8000)
    return path


class VoiceTrackTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_word_times_spread_across_the_measured_read(self):
        wavs = {scene["id"]: _tone(self.dir / f"{scene['id']}.wav", 2.0)
                for scene in NARRATION["scenes"]}
        voiced = clock_from_voice(ACT, NARRATION, wavs, lead_in=0.5)
        clock = build_clock(voiced, ACT)
        first = find_word(clock, "a02", "frontier")
        # a02 opens at 10 s, the read starts at 10.5 s, six words over 2 s of speech,
        # so "frontier" (the third word) is a third of a second into the read.
        self.assertAlmostEqual(first["start_s"], 11.1667, places=2)
        self.assertEqual(clock["estimated"], [])  # times came from the files

    def test_speech_past_the_window_refuses(self):
        wavs = {scene["id"]: _tone(self.dir / f"{scene['id']}.wav", 2.0)
                for scene in NARRATION["scenes"]}
        wavs["a02"] = _tone(self.dir / "long.wav", 9.8)
        with self.assertRaises(VoiceError) as caught:
            place_voice(ACT, NARRATION, wavs, self.dir / "out.wav", lead_in=0.4)
        self.assertIn("a02", str(caught.exception))
        self.assertIn("past the scene", str(caught.exception))

    def test_narration_for_a_scene_the_act_lacks_refuses(self):
        wavs = {"a01": _tone(self.dir / "a01.wav", 1.0),
                "zzz": _tone(self.dir / "zzz.wav", 1.0)}
        with self.assertRaises(VoiceError):
            place_voice(ACT, NARRATION, wavs, self.dir / "out.wav")

    def test_no_matching_files_refuses(self):
        with self.assertRaises(VoiceError):
            place_voice(ACT, NARRATION, {}, self.dir / "out.wav")

    @unittest.skipUnless(HAVE_FFMPEG, "ffmpeg is needed to build the track")
    def test_the_track_is_the_length_of_the_act(self):
        wavs = {scene["id"]: _tone(self.dir / f"{scene['id']}.wav", 2.0)
                for scene in NARRATION["scenes"]}
        report = place_voice(ACT, NARRATION, wavs, self.dir / "voice.wav", lead_in=0.4)
        self.assertEqual(report["duration_s"], 30.0)
        self.assertAlmostEqual(wav_duration(self.dir / "voice.wav"), 30.0, places=1)
        self.assertEqual([item["id"] for item in report["placements"]], ["a01", "a02", "a03"])

    def test_the_shipped_script_matches_the_shipped_act(self):
        from r2v.spec.build import expand, load
        act = expand(load("specs/learning-world.spec.json"),
                     load("examples/learning-world/narration-timed.json"))
        narration = read_json("examples/learning-world/narration.json")
        self.assertEqual([s["id"] for s in narration["scenes"]],
                         [s["id"] for s in act["scenes"]])


if __name__ == "__main__":
    unittest.main()
