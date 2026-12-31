"""The narration clock: a camera move keyed to a word, or a refusal."""
from __future__ import annotations

import unittest

from r2v.adapters.act import ActError, build_act_page
from r2v.adapters.clock import (ClockError, build_clock, check_cues, find_word,
                                resolve_camera, resolve_cue)
from r2v.core.config import DEFAULTS

ACT = {
    "id": "a", "duration_s": 30.0,
    "scenes": [{"id": "s01", "start_s": 0.0, "end_s": 15.0},
               {"id": "s02", "start_s": 15.0, "end_s": 30.0}],
    "camera": [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}],
    "objects": [],
}
NARRATION = {"scenes": [
    {"id": "s01", "duration_s": 15.0,
     "words": [{"word": "twenty", "start_s": 1.0, "end_s": 1.4},
               {"word": "three", "start_s": 1.4, "end_s": 1.8},
               {"word": "pairs", "start_s": 9.0, "end_s": 9.5},
               {"word": "pairs", "start_s": 12.0, "end_s": 12.4}]},
    {"id": "s02", "duration_s": 15.0, "text": "and here is why that is even odds"},
]}


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.clock = build_clock(NARRATION, ACT)

    def test_measured_words_keep_their_times_and_are_not_estimated(self):
        entry = find_word(self.clock, "s01", "three")
        self.assertEqual(entry["start_s"], 1.4)
        self.assertNotIn("s01", self.clock["estimated"])

    def test_a_scene_without_timings_is_spread_and_marked_estimated(self):
        self.assertIn("s02", self.clock["estimated"])
        words = self.clock["scenes"]["s02"]["words"]
        self.assertEqual(words[0]["word"], "and")
        self.assertGreaterEqual(words[-1]["start_s"], 15.0)

    def test_a_cue_resolves_to_the_word(self):
        self.assertEqual(resolve_cue({"scene": "s01", "word": "pairs"}, self.clock), 9.0)

    def test_the_second_occurrence_is_a_different_moment(self):
        self.assertEqual(resolve_cue({"scene": "s01", "word": "pairs", "occurrence": 2},
                                     self.clock), 12.0)

    def test_a_word_that_is_not_spoken_refuses(self):
        with self.assertRaises(ClockError) as caught:
            resolve_cue({"scene": "s01", "word": "logarithm"}, self.clock)
        self.assertIn("not spoken", str(caught.exception))

    def test_a_scene_with_no_narration_refuses(self):
        with self.assertRaises(ClockError) as caught:
            resolve_cue({"scene": "s09", "word": "pairs"}, self.clock)
        self.assertIn("no narration", str(caught.exception))

    def test_an_offset_past_the_window_refuses(self):
        with self.assertRaises(ClockError) as caught:
            resolve_cue({"scene": "s01", "word": "pairs", "occurrence": 2, "offset_s": 5.0},
                        self.clock)
        self.assertIn("outside that scene's window", str(caught.exception))

    def test_camera_keys_resolve_in_time_order(self):
        act = {**ACT, "camera": [{"t_word": "pairs", "scene": "s01", "x": 0, "y": 0, "zoom": 2.0},
                                 {"t": 0.0, "x": 0, "y": 0, "zoom": 1.0}]}
        keys = resolve_camera(act, self.clock)
        self.assertEqual([key["t"] for key in keys], [0.0, 9.0])
        self.assertEqual(keys[1]["keyed_to"]["word"], "pairs")

    def test_the_build_refuses_a_cue_on_a_word_that_is_gone(self):
        act = {**ACT, "camera": [{"t_word": "logarithm", "scene": "s01", "zoom": 2.0}],
               "narration": NARRATION}
        with self.assertRaises(ActError) as caught:
            build_act_page(act, DEFAULTS["identity"], 1920, 1080)
        self.assertIn("not spoken", str(caught.exception))

    def test_the_build_accepts_a_cue_on_a_word_that_is_there(self):
        act = {**ACT, "camera": [{"t": 0.0, "x": 0, "y": 0, "zoom": 1.0},
                                 {"t_word": "pairs", "scene": "s01", "x": 0, "y": 0, "zoom": 2.0}],
               "narration": NARRATION}
        page, facts = build_act_page(act, DEFAULTS["identity"], 1920, 1080)
        self.assertIn("9", page)
        self.assertEqual(check_cues(act, self.clock), [])
