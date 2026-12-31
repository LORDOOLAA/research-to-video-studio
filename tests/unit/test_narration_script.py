"""The act's narration script must be speakable before anyone spends a voice on it."""
from __future__ import annotations

import unittest

from r2v.adapters.clock import build_clock
from r2v.core.util import read_json

NARRATION = "examples/learning-world/narration.json"
ACT = "examples/learning-world/act-learning.json"


class NarrationScriptTests(unittest.TestCase):
    def setUp(self):
        from r2v.spec.build import expand, load
        self.narration = read_json(NARRATION)
        self.act = expand(load("specs/learning-world.spec.json"),
                          load("examples/learning-world/narration-timed.json"))

    def test_every_scene_has_words_to_speak(self):
        for scene in self.narration["scenes"]:
            self.assertTrue(scene.get("text", "").strip(), f"{scene['id']} has no text")

    def test_scene_ids_match_the_act(self):
        self.assertEqual([scene["id"] for scene in self.narration["scenes"]],
                         [scene["id"] for scene in self.act["scenes"]])

    def test_every_cue_names_a_word_that_is_actually_spoken(self):
        for scene in self.narration["scenes"]:
            spoken = [word.strip(".,").lower() for word in scene["text"].split()]
            for cue in scene.get("cues", []):
                self.assertIn(cue["word"].lower(), spoken,
                              f"{scene['id']}: cue on {cue['word']!r} but it is not spoken")

    def test_the_clock_spreads_a_script_with_no_measured_timings(self):
        clock = build_clock(self.narration, self.act)
        self.assertEqual(sorted(clock["estimated"]),
                         ["a01", "a02", "a03"])
        first = clock["scenes"]["a02"]["words"][0]
        self.assertEqual(first["word"], "then")


if __name__ == "__main__":
    unittest.main()
