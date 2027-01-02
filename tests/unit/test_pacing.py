"""A paced scene has to draw every sentence it speaks.

The film that was unwatchable had scenes whose sentences went by with nothing happening on
screen. Pacing says which sentence a content item belongs to and when it happens, and the
validator refuses a paced scene whose sentences have no visual event.
"""
from __future__ import annotations

import copy
import json
import pathlib
import unittest

from r2v.modules.story.pacing import check_pacing, sentences

# The corrected storyboard from the rejected episode, if it is on this machine. It is the
# shape the schema was matched against, so it is the best fixture there is.
REAL = pathlib.Path("/downloads/storyboard-pacing-b5632434.json")

SCRIPT = {"scenes": [{"id": "s01", "idea": "a",
                      "narration": "Every cell here is one setting. Then the frontier moves. "
                                   "And then it stops."}]}


def _storyboard(items, duration=12.0):
    return {"scenes": [{"id": "s01", "script_scene_id": "s01", "duration_s": duration,
                        "visual_kind": "diagram", "content": {"items": items}}]}


def _item(beat, at_s=None, draw_to_s=None):
    item = {"id": f"i{beat}", "type": "reveal", "beat": beat}
    if at_s is not None:
        item["at_s"] = at_s
    if draw_to_s is not None:
        item["draw_to_s"] = draw_to_s
    return item


class ASentenceNeedsAVisualEventTests(unittest.TestCase):
    def test_a_scene_that_draws_every_sentence_passes(self):
        self.assertEqual(check_pacing(_storyboard([_item(1, 0.5), _item(2, 4.0), _item(3, 8.0)]),
                                      SCRIPT), [])

    def test_a_sentence_with_nothing_on_screen_refuses_and_quotes_it(self):
        problems = check_pacing(_storyboard([_item(1, 0.5), _item(3, 8.0)]), SCRIPT)
        sentence = [problem for problem in problems if "has no visual event" in problem]
        self.assertEqual(len(sentence), 1, problems)
        self.assertIn("sentence 2 of 3 has no visual event", sentence[0])
        self.assertIn("Then the frontier moves.", sentence[0])

    def test_a_beat_past_the_last_sentence_refuses(self):
        problems = check_pacing(_storyboard([_item(1), _item(2), _item(3), _item(4)]), SCRIPT)
        self.assertTrue(any("points at sentence 4" in problem for problem in problems))

    def test_a_time_outside_the_scene_refuses(self):
        problems = check_pacing(_storyboard([_item(1, 0.0), _item(2, 4.0), _item(3, 14.0)]),
                                SCRIPT)
        self.assertTrue(any("outside the scene's 12s" in problem for problem in problems))

    def test_a_drawing_that_finishes_before_it_starts_refuses(self):
        problems = check_pacing(_storyboard([_item(1, 2.0, 1.0), _item(2, 4.0), _item(3, 8.0)]),
                                SCRIPT)
        self.assertTrue(any("not after it starts" in problem for problem in problems))

    def test_a_draw_span_may_end_inside_the_scene(self):
        self.assertEqual(check_pacing(_storyboard([_item(1, 0.0, 3.0), _item(2, 4.0),
                                                   _item(3, 8.0)]), SCRIPT), [])

    def test_items_without_beats_keep_the_renderers_own_behaviour(self):
        unpaced = _storyboard([{"id": "a", "type": "reveal"},
                               {"id": "b", "type": "reveal"}])
        self.assertEqual(check_pacing(unpaced, SCRIPT), [])

    def test_a_scene_with_no_items_is_unchanged(self):
        self.assertEqual(check_pacing({"scenes": [{"id": "s01", "duration_s": 12.0,
                                                   "content": {"title": "x"}}]}, SCRIPT), [])

    def test_sentences_are_split_where_a_reader_hears_them_end(self):
        self.assertEqual(sentences("One. Two! Three?"), ["One.", "Two!", "Three?"])

    def test_the_schema_carries_the_three_pacing_keys(self):
        import json
        import pathlib
        schema = json.loads((pathlib.Path(__file__).resolve().parents[2] /
                             "schemas" / "storyboard.schema.json").read_text())
        paced = schema["$defs"]["paced_item"]["properties"]
        self.assertEqual(sorted(paced), ["at_s", "beat", "draw_to_s", "end_s", "target", "why"])
        scene = schema["properties"]["scenes"]["items"]["properties"]
        for key in ("sentences", "pacing", "narration", "engine"):
            self.assertIn(key, scene)


class TheRealStoryboardTests(unittest.TestCase):
    """The file the schema was matched against has to pass, and its defects have to fire."""

    def setUp(self):
        if not REAL.exists():
            self.skipTest("the corrected storyboard is not on this machine")
        self.board = json.loads(REAL.read_text())
        self.script = {"scenes": [{"id": scene["id"], "narration": scene.get("narration", "")}
                                  for scene in self.board["scenes"]]}

    def test_the_corrected_storyboard_passes(self):
        self.assertEqual(check_pacing(self.board, self.script), [])

    def test_a_sentence_with_its_events_removed_refuses_and_quotes_it(self):
        board = copy.deepcopy(self.board)
        scene = next(scene for scene in board["scenes"]
                     if len((scene.get("pacing") or {}).get("events") or []) > 3)
        events = scene["pacing"]["events"]
        victim = events[1]["beat"]
        scene["pacing"]["events"] = [event for event in events if event["beat"] != victim]
        problems = check_pacing(board, self.script)
        self.assertTrue(any(f"sentence {victim} of" in problem and "no visual event" in problem
                            for problem in problems), problems[:3])

    def test_a_stretch_with_nothing_in_it_refuses(self):
        board = copy.deepcopy(self.board)
        scene = next(scene for scene in board["scenes"] if scene["duration_s"] > 12)
        scene["pacing"]["events"] = [event for event in scene["pacing"]["events"]
                                     if event["at_s"] < 4.0]
        scene["sentences"] = [{"beat": 1, "text": "one"}]
        problems = check_pacing(board, self.script)
        self.assertTrue(any("has nothing happening" in problem for problem in problems),
                        problems[:3])

    def test_an_event_with_no_reason_refuses(self):
        board = copy.deepcopy(self.board)
        board["scenes"][0]["pacing"]["events"][0].pop("why", None)
        problems = check_pacing(board, self.script)
        self.assertTrue(any("has no reason" in problem for problem in problems), problems[:3])


class DrawSpansTests(unittest.TestCase):
    def test_end_s_is_a_draw_span(self):
        board = {"scenes": [{"id": "s01", "duration_s": 8.0,
                             "sentences": [{"beat": 1, "text": "one"}],
                             "pacing": {"events": [
                                 {"beat": 1, "at_s": 0.5, "end_s": 7.0, "target": "grid",
                                  "why": "draws"}]}}]}
        self.assertEqual(check_pacing(board, {"scenes": []}), [])

    def test_draw_to_s_is_the_same_thing_under_its_other_name(self):
        board = {"scenes": [{"id": "s01", "duration_s": 8.0,
                             "sentences": [{"beat": 1, "text": "one"}],
                             "pacing": {"events": [
                                 {"beat": 1, "at_s": 0.5, "draw_to_s": 7.0, "target": "grid",
                                  "why": "draws"}]}}]}
        self.assertEqual(check_pacing(board, {"scenes": []}), [])


if __name__ == "__main__":
    unittest.main()
