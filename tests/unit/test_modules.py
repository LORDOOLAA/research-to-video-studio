"""Discovery, evaluation, curriculum, claims, story and selection."""
from __future__ import annotations

import unittest

from tests.support import config, load_example

from r2v.adapters.base import Capabilities, EnginePlan, ProbeResult, RenderResult
from r2v.modules.curriculum import graph as curriculum
from r2v.modules.direction.selector import Selector
from r2v.modules.discovery.pipeline import discover, normalise_title
from r2v.modules.evaluation import AXES, evaluate
from r2v.modules.research.claims import number_binding, traceability, verify, word_numbers
from r2v.modules.story.script import check_script, check_storyboard, estimate_seconds


class DiscoveryTests(unittest.TestCase):
    def test_deduplicates_by_title_and_keeps_every_source(self):
        def fetch_json(url):
            return {"results": [{"id": "https://openalex/W1", "doi": "https://doi.org/10.1/x",
                                 "title": "A Study of Things", "publication_year": 2020,
                                 "cited_by_count": 5, "type": "article"}]}

        def fetch_bytes(url):
            return b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
            <entry><id>http://arxiv.org/abs/1234.5678</id><title>A study of things</title>
            <summary>s</summary><published>2020-01-01T00:00:00Z</published>
            <author><name>A Person</name></author></entry></feed>"""

        result = discover("things", sources=["arxiv", "openalex"], limit=1,
                          fetch_json_fn=fetch_json, fetch_bytes_fn=fetch_bytes,
                          sleep=lambda _: None, log=lambda _: None)
        self.assertEqual(result["count"], 1)
        self.assertEqual(result["candidates"][0]["sources"], ["arxiv", "openalex"])

    def test_a_dead_source_is_recorded_and_does_not_kill_the_run(self):
        def broken(url):
            raise RuntimeError("503")

        result = discover("things", sources=["arxiv"], limit=1, fetch_bytes_fn=broken,
                          sleep=lambda _: None, log=lambda _: None)
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["failures"][0]["source"], "arxiv")

    def test_title_normalisation_ignores_punctuation(self):
        self.assertEqual(normalise_title("A Study: of Things!"), normalise_title("a study of things"))


class EvaluationTests(unittest.TestCase):
    def _scores(self, value=4, why="because"):
        return {axis: {"score": value, "why": why} for axis in AXES}

    def test_requires_every_axis_with_a_reason(self):
        scores = self._scores()
        scores["accessibility"]["why"] = "  "
        with self.assertRaises(ValueError):
            evaluate({"p1": {"scores": scores}})
        incomplete = self._scores()
        del incomplete["accessibility"]
        with self.assertRaises(ValueError):
            evaluate({"p1": {"scores": incomplete}})

    def test_a_rejection_overrides_a_perfect_score(self):
        result = evaluate({"p1": {"scores": self._scores(5),
                                  "rejections": ["no accessible full text"]}})
        self.assertEqual(result["ranked"][0]["verdict"], "reject")
        self.assertIsNone(result["winner"])

    def test_ranking_and_winner(self):
        result = evaluate({"low": {"scores": self._scores(2)},
                           "high": {"scores": self._scores(5)}})
        self.assertEqual(result["ranked"][0]["paper_id"], "high")
        self.assertEqual(result["winner"], "high")

    def test_unknown_rejection_reason_is_refused(self):
        with self.assertRaises(ValueError):
            evaluate({"p1": {"scores": self._scores(3), "rejections": ["I did not like it"]}})


class CurriculumTests(unittest.TestCase):
    def setUp(self):
        self.graph = load_example("curriculum") if False else {
            "channel": "t",
            "concepts": {
                "a": {"prereq": [], "season": 1},
                "b": {"prereq": ["a"], "season": 1},
                "c": {"prereq": ["b"], "season": 2},
            },
            "episodes": [{"episode": "e1", "concepts_introduced": ["a"],
                          "status": "produced"}],
        }

    def test_validate_catches_unknown_prereq_and_cycle(self):
        broken = {"concepts": {"a": {"prereq": ["missing"]}}, "episodes": []}
        self.assertTrue(any("not a concept" in p for p in curriculum.validate(broken)))
        cyclic = {"concepts": {"a": {"prereq": ["b"]}, "b": {"prereq": ["a"]}}, "episodes": []}
        self.assertTrue(any("cycle" in p for p in curriculum.validate(cyclic)))
        self.assertEqual(curriculum.validate(self.graph), [])

    def test_closure_is_teachable_order(self):
        self.assertEqual(curriculum.prereq_closure(self.graph["concepts"], ["c"]), ["a", "b", "c"])

    def test_place_reports_blocked_prerequisites(self):
        placement = curriculum.place(self.graph, "p1", ["c"])
        self.assertEqual(len(placement["blocked"]), 1)
        self.assertIn("b", placement["blocked"][0])
        ok = curriculum.place(self.graph, "p1", ["b"])
        self.assertEqual(ok["blocked"], [])
        self.assertEqual(ok["prerequisites_met_by"], {"a": "e1"})

    def test_next_ready_and_coverage(self):
        ready = [name for _, name, _ in curriculum.next_ready(self.graph)]
        self.assertEqual(ready, ["b"])
        coverage = curriculum.coverage(self.graph)
        self.assertEqual((coverage["concepts_total"], coverage["concepts_taught"]), (3, 1))


class ClaimsTests(unittest.TestCase):
    def test_reproduced_claim_needs_a_reproduction_that_ran(self):
        ledger = {"claims": [{"id": "c1", "statement": "s", "provenance": "reproduced",
                              "source_locator": "table 1", "value": 1,
                              "reproduction_id": "r1"}]}
        analysis = {"reproductions": [{"id": "r1", "what": "w", "status": "attempted",
                                       "code": "count.py", "command": "python3 count.py", "environment": "python 3.13", "output": "365", "deterministic": True}]}
        problems = verify(ledger, analysis)
        self.assertTrue(any("does not support" in p for p in problems))
        analysis["reproductions"][0]["status"] = "reproduced"
        self.assertEqual(verify(ledger, analysis), [])

    def test_missing_locator_and_duplicate_ids(self):
        ledger = {"claims": [
            {"id": "c1", "statement": "s", "provenance": "established", "source_locator": ""},
            {"id": "c1", "statement": "s", "provenance": "established", "source_locator": "p1"},
        ]}
        problems = verify(ledger, None)
        self.assertTrue(any("duplicate" in p for p in problems))
        self.assertTrue(any("source_locator" in p for p in problems))

    def test_traceability_finds_unknown_and_unused(self):
        ledger = {"claims": [{"id": "c1"}, {"id": "c2"}]}
        report = traceability([{"id": "s01", "claim_ids": ["c1", "c9"]}], ledger)
        self.assertTrue(any("c9" in problem for problem in report["unknown"]))
        self.assertEqual(report["unused"], ["c2"])


class StoryTests(unittest.TestCase):
    def test_estimate_seconds_from_words(self):
        self.assertAlmostEqual(estimate_seconds("one two three four", 2.0), 2.0)

    def test_script_checks(self):
        script = {"scenes": [
            {"id": "s01", "idea": "a", "narration": "word " * 400},
            {"id": "s01", "idea": "a", "narration": ""},
        ]}
        problems = check_script(script, {"claims": []}, max_scene_s=25)
        self.assertTrue(any("duplicate" in p for p in problems))
        self.assertTrue(any("no narration" in p for p in problems))
        self.assertTrue(any("exceeds" in p for p in problems))

    def test_storyboard_checks_missing_scene_and_runtime(self):
        script = {"scenes": [{"id": "s01", "idea": "a", "narration": "x"},
                             {"id": "s02", "idea": "b", "narration": "y"}]}
        storyboard = {"scenes": [{"id": "s01", "duration_s": 2.0, "visual_kind": "text_card"}]}
        problems = check_storyboard(storyboard, script, None, target_minutes=10,
                                    tolerance_minutes=1, min_scene_s=4, max_scene_s=45)
        self.assertTrue(any("no storyboard entry" in p for p in problems))
        self.assertTrue(any("shorter than" in p for p in problems))


class _FakeAdapter:
    def __init__(self, engine_id, caps, available=True, plan_ok=True):
        self.id = engine_id
        self.capabilities = caps
        self._available = available
        self._plan_ok = plan_ok

    def probe(self):
        return ProbeResult.usable() if self._available else ProbeResult.absent("not here")

    def plan(self, scene, identity):
        return EnginePlan(True, "fine") if self._plan_ok else EnginePlan.refuse("cannot")

    def render(self, scene, ctx):
        return RenderResult(scene["id"], self.id, None, False, 0, 0)


class SelectorTests(unittest.TestCase):
    def _scene(self, kind="text_card", duration=10.0):
        return {"id": "s01", "visual": {"kind": kind, "content": {}},
                "duration": {"target_s": duration}}

    def test_refuses_wrong_kind_and_absent_engine(self):
        caps_text = Capabilities(("text_card",), True, True, True, "MIT")
        caps_chart = Capabilities(("statistical_chart",), True, True, True, "MIT")
        selector = Selector({"a": _FakeAdapter("a", caps_chart),
                             "b": _FakeAdapter("b", caps_text, available=False)},
                            config(engines={"allow": ["a", "b"]}))
        selection = selector.choose(self._scene())
        self.assertEqual(selection.engine_id, "")
        reasons = {item["id"]: item["why"] for item in selection.rejected}
        self.assertIn("does not declare", reasons["a"])
        self.assertIn("absent", reasons["b"])

    def test_noncommercial_engine_is_excluded_unless_the_channel_opts_in(self):
        caps = Capabilities(("text_card",), False, False, False, "noncommercial")
        selector = Selector({"nc": _FakeAdapter("nc", caps)},
                            config(engines={"allow": ["nc"]}))
        self.assertEqual(selector.choose(self._scene()).engine_id, "")
        opted_in = Selector({"nc": _FakeAdapter("nc", caps)},
                            config(engines={"allow": ["nc"], "allow_noncommercial": True}))
        self.assertEqual(opted_in.choose(self._scene()).engine_id, "nc")

    def test_reuse_penalty_can_change_the_choice(self):
        caps = Capabilities(("text_card",), True, True, True, "MIT")
        cfg = config(engines={"allow": ["a", "b"], "preferences": {"a": 1.0, "b": 0.9},
                              "reuse_penalty": 0.5})
        selector = Selector({"a": _FakeAdapter("a", caps), "b": _FakeAdapter("b", caps)}, cfg)
        self.assertEqual(selector.choose(self._scene()).engine_id, "a")
        self.assertEqual(selector.choose(self._scene(), previous_engine="a").engine_id, "b")

    def test_ties_break_on_id_for_reproducibility(self):
        caps = Capabilities(("text_card",), True, True, True, "MIT")
        cfg = config(engines={"allow": ["a", "z"], "preferences": {"z": 1.0, "a": 1.0}})
        selector = Selector({"z": _FakeAdapter("z", caps), "a": _FakeAdapter("a", caps)}, cfg)
        self.assertEqual(selector.choose(self._scene()).engine_id, "a")


if __name__ == "__main__":
    unittest.main()


class ReproductionRecordTests(unittest.TestCase):
    """A status field is not evidence that anything ran."""

    def _ledger(self) -> dict:
        return {"claims": [{"id": "c.one", "provenance": "reproduced", "value": "0.5073",
                            "source_locator": "Table 2", "reproduction_id": "r.one"}]}

    def test_a_bare_status_is_refused(self):
        analysis = {"reproductions": [{"id": "r.one", "what": "the simulation",
                                       "status": "reproduced"}]}
        problems = verify(self._ledger(), analysis)
        joined = " ".join(problems)
        self.assertIn("no code", joined)
        self.assertIn("no command", joined)
        self.assertIn("no environment", joined)
        self.assertIn("no output", joined)
        self.assertIn("neither a seed", joined)

    def test_a_complete_record_passes(self):
        analysis = {"reproductions": [{
            "id": "r.one", "what": "the simulation", "status": "reproduced",
            "code": "simulate.py", "command": "python3 simulate.py --n 100000",
            "environment": "python 3.13, numpy 2.1", "output": "0.5073",
            "deterministic": True}]}
        self.assertEqual(verify(self._ledger(), analysis), [])

    def test_an_unused_record_is_checked_too(self):
        analysis = {"reproductions": [{"id": "r.other", "what": "x", "status": "attempted"}]}
        problems = verify({"claims": []}, analysis)
        self.assertTrue(any("r.other" in problem for problem in problems))


class NumberBindingTests(unittest.TestCase):
    """A number in the words or the picture has to come from a cited claim."""

    def _ledger(self) -> dict:
        return {"claims": [{"id": "c.one", "value": "0.5073", "statement": "about half"}]}

    def test_the_fabricated_sentence_is_refused(self):
        script = {"scenes": [{"id": "s1", "claim_ids": ["c.one"],
                              "narration": "It cures insomnia in 99% of cases."}]}
        report = number_binding(script["scenes"], self._ledger())
        self.assertEqual(len(report["unbound"]), 1)
        self.assertIn("99%", report["unbound"][0])

    def test_the_same_number_in_percent_form_is_bound(self):
        script = {"scenes": [{"id": "s1", "claim_ids": ["c.one"],
                              "narration": "The answer is 50.73%."}]}
        self.assertEqual(number_binding(script["scenes"], self._ledger())["unbound"], [])

    def test_a_number_in_the_picture_is_bound_too(self):
        script = {"scenes": [{"id": "s1", "claim_ids": ["c.one"], "narration": "Look."}]}
        storyboard = [{"id": "s1", "visual": {"content": {"title": "a chart",
                                                          "series": {"values": [99]}}}}]
        report = number_binding(script["scenes"], self._ledger(), storyboard)
        self.assertEqual(len(report["unbound"]), 1)

    def test_a_scene_citing_nothing_cannot_carry_a_number(self):
        script = {"scenes": [{"id": "s1", "claim_ids": [], "narration": "There are 23 people."}]}
        self.assertEqual(len(number_binding(script["scenes"], self._ledger())["unbound"]), 1)


class WordNumberTests(unittest.TestCase):
    """The demo says "twenty three", so the check has to read words, not only digits."""

    def test_a_spelled_number_is_read(self):
        self.assertEqual(word_numbers("a room of twenty three people"),
                         [{"text": "twenty three", "number": "23"}])

    def test_a_hundred_and_eighty_three_is_one_number(self):
        self.assertEqual(word_numbers("nearer a hundred and eighty three")[0]["number"], "183")

    def test_a_spoken_decimal_is_read(self):
        self.assertEqual(word_numbers("about one point one seven seven")[0]["number"], "1.177")

    def test_ordinary_english_is_not_a_number(self):
        self.assertEqual(word_numbers("subtract from one"), [])
        self.assertEqual(word_numbers("one of them"), [])

    def test_a_spelled_fabrication_is_refused(self):
        ledger = {"claims": [{"id": "c.one", "value": "0.5073"}]}
        script = [{"id": "s1", "claim_ids": ["c.one"],
                   "narration": "It helps ninety nine percent of people."}]
        self.assertEqual(len(number_binding(script, ledger)["unbound"]), 1)

    def test_a_rounded_spoken_value_matches_the_ledger(self):
        ledger = {"claims": [{"id": "c.one", "value": "1.1774"}]}
        script = [{"id": "s1", "claim_ids": ["c.one"],
                   "narration": "about one point one seven seven"}]
        self.assertEqual(number_binding(script, ledger)["unbound"], [])
