"""A paced scene has to draw every sentence it speaks.

The film that was unwatchable had scenes whose sentences went by with nothing happening on
screen. Pacing says which sentence a content item belongs to and when it happens, and the
validator refuses a paced scene whose sentences have no visual event.
"""
from __future__ import annotations

import unittest

from r2v.modules.story.pacing import check_pacing, sentences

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
        self.assertEqual(len(problems), 1)
        self.assertIn("sentence 2 of 3 has no visual event", problems[0])
        self.assertIn("Then the frontier moves.", problems[0])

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
        self.assertEqual(sorted(paced), ["at_s", "beat", "draw_to_s"])


if __name__ == "__main__":
    unittest.main()
