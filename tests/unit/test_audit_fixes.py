"""Regressions for the defects the second audit found and fixed."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from r2v.adapters.act import ActError, build_act_page, source_hash
from r2v.core.artifacts import ArtifactStore
from r2v.core.config import DEFAULTS
import json
import os
import shutil
import subprocess
import sys
from r2v import pipeline
from r2v.core.project import Project
from r2v.adapters.actscene import prepare_acts
from r2v.modules.video.subtitles import split_cue
from r2v.core.approvals import record, require_approval
from r2v.core.config import DEFAULTS, Config
from r2v.modules.discovery.pipeline import discover, normalise_title
from r2v.core.freshness import require_fresh
from r2v.core.errors import StageError
from r2v.modules.research.claims import number_binding
from r2v.pipeline import cross_checks, schemas_dir
from r2v.spec.build import SpecError, evaluate

MARK = "</script><b>MARK</b>"


def _act(**over):
    obj = {"id": "t", "type": "text", "text": "hello", "x": 10, "y": 20, "born": 0,
           "space": "screen", "source": "x", "source_sha256": source_hash("x")}
    obj.update(over)
    return {"duration_s": 1, "objects": [obj]}


class StoryboardGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ArtifactStore(Path(self.tmp.name), schemas_dir())

    def test_an_incomplete_storyboard_is_refused(self):
        store = self.store
        store.read = lambda name: {"scenes": [{"id": "s01", "narration": ""},
                                              {"id": "s02", "narration": ""}]} \
            if name == "script" else {"claims": []}
        store.exists = lambda name: name in ("script", "claims")
        problems = cross_checks("storyboard",
                                {"scenes": [{"id": "s01", "script_scene_id": "s01",
                                             "duration_s": 5}]}, store)
        self.assertTrue(any("no storyboard entry" in p for p in problems), problems)

    def test_an_uncited_number_in_storyboard_content_is_found(self):
        report = number_binding([{"id": "s01", "claim_ids": [], "narration": ""}], {"claims": []},
                                [{"id": "s01", "content": {"title": "99% of rooms"}}])
        self.assertTrue(report["unbound"])


class ActEscapingTests(unittest.TestCase):
    def test_scene_data_cannot_close_the_script_element(self):
        act = _act(text=MARK)
        act["scenes"] = [{"id": "s", "note": MARK}]
        try:
            page, _ = build_act_page(act, DEFAULTS["identity"], 240, 140, strict=False)
        except ActError:
            return  # refusing is also safe
        self.assertNotIn(MARK, page)

    def test_an_attribute_value_with_markup_is_refused(self):
        with self.assertRaises(ActError):
            build_act_page(_act(fill='red"><b>'), DEFAULTS["identity"], 240, 140, strict=False)


class EvaluatorTests(unittest.TestCase):
    def test_python_attributes_are_refused(self):
        for expression in ("(1).__class__", "'a'.upper", "palette.__class__"):
            with self.subTest(expression), self.assertRaises(SpecError):
                evaluate(expression, {"palette": {}})

    def test_dotted_table_keys_still_work(self):
        self.assertEqual(evaluate("palette.ink", {"palette": {"ink": "#000000"}}), "#000000")


def unbound(narration, value, unit, content=None):
    ledger = {"claims": [{"id": "c", "value": value, "unit": unit}]}
    return number_binding([{"id": "s01", "claim_ids": ["c"], "narration": narration}], ledger,
                          [{"id": "s01", "visual": {"content": content or {}}}])["unbound"]


class T1FactCheckTests(unittest.TestCase):
    def test_a_count_is_not_a_percentage(self):
        self.assertTrue(unbound("The chance is 253 percent.", 253, "pairs"))

    def test_a_probability_as_percent_is_accepted(self):
        self.assertEqual(unbound("The chance is 50.73 percent.", "0.5073", "probability"), [])

    def test_a_percent_sign_on_a_fraction_is_not_the_fraction(self):
        self.assertTrue(unbound("The chance is 0.5073 percent.", "0.5073", "probability"))

    def test_a_hundredfold_error_on_a_count_is_refused(self):
        self.assertTrue(unbound("There are 2.53 pairs.", 253, "pairs"))

    def test_small_number_words_with_a_multiplier_are_checked(self):
        self.assertTrue(unbound("It is nine times more likely.", "0.5073", "probability"))

    def test_eight_out_of_ten_is_checked(self):
        self.assertTrue(unbound("It fails in eight out of ten rooms.", "0.5073", "probability"))

    def test_a_data_claim_does_not_exempt_the_title(self):
        self.assertTrue(unbound("", "0.5073", "probability",
                                {"data_claim": "c", "series": {"values": [0.1]},
                                 "title": "Proven in 99% of rooms"}))


class NumberPrecisionTests(unittest.TestCase):
    def test_a_near_miss_on_a_whole_number_is_refused(self):
        for claimed, spoken, unit in ((253, "254", "pairs"), (364, "365", "days"),
                                      (1912, "1921", "year")):
            self.assertTrue(unbound(f"It is {spoken}.", claimed, unit), spoken)
        self.assertTrue(unbound("It is 1.", "0.5073", "probability"))

    def test_honest_rounding_is_accepted(self):
        self.assertEqual(unbound("About 1.177 or 1.18.", "1.1774", "multiplier"), [])
        self.assertEqual(unbound("About 50.7 percent.", "0.5073", "probability"), [])

    def test_percent_units_work_both_ways(self):
        self.assertEqual(unbound("It is 40 percent, or 0.4.", 40, "percent"), [])
        self.assertTrue(unbound("It is 40.", 40, "percent"))

    def test_a_missing_unit_does_not_make_a_count_a_percentage(self):
        self.assertTrue(unbound("It is 253 percent.", 253, None))

    def test_per_and_of_are_grammar_unless_they_make_arithmetic(self):
        self.assertEqual(unbound("There are twenty three per room.", 23, "people"), [])
        self.assertEqual(unbound("The first of two people.", 23, "people"), [])

    def test_a_sentence_in_data_labels_is_checked(self):
        self.assertTrue(unbound("", "0.5073", "probability",
                                {"data_claim": "c", "series": {"values": [0.1],
                                 "labels": ["Proven in 99% of rooms"]}}))


class ReproductionEvidenceTests(unittest.TestCase):
    def _submit(self, code, output="out.txt", output_text="1\n"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            project = Project.init(root / "p", title="t")
            store = pipeline.open_store(project)
            (root / "run.py").write_text("print(1)\n")
            if output_text is not None:
                (root / output).write_text(output_text)
            record = {"id": "r1", "what": "w", "status": "reproduced", "code": code,
                      "command": "c", "environment": "e", "output": output,
                      "deterministic": True}
            path = root / "analysis.json"
            path.write_text(json.dumps({"paper_id": "p", "summary": "s", "limitations": ["l"],
                                        "sections": [{"heading": "h", "summary": "s"}],
                                        "reproductions": [record]}))
            pipeline.submit(project, store, "research", path)
            return store.read("analysis")["reproductions"][0]

    def test_a_record_naming_no_real_file_is_refused(self):
        for code in ("x", "../../etc/passwd", "/etc/passwd"):
            with self.assertRaises(StageError):
                self._submit(code)

    def test_a_real_file_is_hashed(self):
        self.assertEqual(len(self._submit("run.py")["code_sha256"]), 64)

    def test_an_output_that_is_a_sentence_is_refused(self):
        with self.assertRaises(StageError):
            self._submit("run.py", output="the count asserted in the fixture",
                         output_text=None)

    def test_an_output_file_that_is_empty_is_refused(self):
        with self.assertRaises(StageError):
            self._submit("run.py", output="out.txt", output_text="")

    def test_an_output_outside_the_project_is_refused(self):
        with self.assertRaises(StageError):
            self._submit("run.py", output="../../etc/passwd", output_text=None)

    def test_a_real_output_file_is_accepted(self):
        self.assertEqual(self._submit("run.py")["output"], "out.txt")


class T2StalenessTests(unittest.TestCase):
    def test_redoing_an_earlier_stage_reopens_later_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Project.init(Path(tmp) / "p", title="t")
            for stage in ("story", "storyboard", "scenes", "render", "assemble", "qa"):
                project.mark(stage, "done")
            project.mark("story", "done", "resubmitted")
            for stage in ("storyboard", "scenes", "render", "assemble", "qa"):
                self.assertNotEqual(project.stage_state(stage), "done", stage)


class FreshnessTests(unittest.TestCase):
    def test_a_hand_edit_upstream_is_seen_down_the_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = pipeline.open_store(Project.init(Path(tmp) / "p", title="t"))
            claims = {"paper_id": "p", "claims": [{"id": "c1", "statement": "s", "value": 1,
                      "provenance": "established", "source_locator": "x"}]}
            script = {"title": "t", "thesis": "h", "scenes": [
                {"id": "s01", "act": 1, "idea": "i", "narration": "words", "claim_ids": ["c1"]}]}
            store.write("claims", claims)
            store.write("script", script)
            require_fresh(store, "script")
            claims["claims"][0]["value"] = 2
            store.write("claims", claims)
            with self.assertRaises(StageError):
                require_fresh(store, "script")


class T3DefaultsTests(unittest.TestCase):
    def test_placeholder_and_excluded_engines_are_not_allowed_by_default(self):
        allow = DEFAULTS["engines"]["allow"]
        for engine in ("mock", "teardown", "factory"):
            self.assertNotIn(engine, allow)

    def test_manim_claims_only_what_it_draws(self):
        from r2v.adapters.manim import build
        self.assertEqual(tuple(build(None).capabilities.kinds), ("math_derivation",))


class T4DiscoveryTests(unittest.TestCase):
    def test_non_latin_titles_stay_distinct(self):
        a, b = normalise_title("Теория вероятностей"), normalise_title("概率论研究")
        self.assertTrue(a and b and a != b)

    def test_old_style_arxiv_ids_keep_their_archive(self):
        from r2v.modules.discovery.sources.arxiv import search
        feed = (b'<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
                b'<id>http://arxiv.org/abs/hep-th/9901001v1</id><title>T</title>'
                b'<summary>s</summary><published>1999-01-01T00:00:00Z</published></entry></feed>')
        self.assertIn("hep-th/9901001", search("q", fetch=lambda *a, **k: feed)[0]["id"])


class DiscoveryOrderTests(unittest.TestCase):
    def test_source_relevance_order_is_kept(self):
        data = {"results": [{"title": "Zeta", "id": "1"}, {"title": "Alpha", "id": "2"}]}
        found = discover("q", sources=["openalex"], fetch_json_fn=lambda *a, **k: data,
                         sleep=lambda s: None)
        self.assertEqual([c["title"] for c in found["candidates"]], ["Zeta", "Alpha"])


class PromptInputTests(unittest.TestCase):
    def test_a_long_input_is_written_whole_not_cut(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Project.init(Path(tmp) / "p", title="t")
            store = pipeline.open_store(project)
            data = {"paper_id": "p", "summary": "x" * 20000 + "THE-END", "limitations": ["l"],
                    "sections": [{"heading": "h", "summary": "s"}]}
            store.write("analysis", data)
            pipeline.prepare(project, store, "verify", Config.load(root=project.root))
            whole = project.stage_dir("verify") / "input-analysis.json"
            self.assertIn("THE-END", whole.read_text())


class ApprovalTests(unittest.TestCase):
    def test_an_approval_is_void_once_the_content_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Project.init(Path(tmp) / "p", title="t")
            store = pipeline.open_store(project)
            claims = {"paper_id": "p", "claims": [{"id": "c1", "statement": "s", "value": 1,
                      "provenance": "established", "source_locator": "x"}]}
            store.write("claims", claims)
            with self.assertRaises(StageError):
                require_approval(project, store, "claims")
            record(project, store, "claims", "Adel")
            require_approval(project, store, "claims")
            claims["claims"][0]["value"] = 2
            store.write("claims", claims)
            with self.assertRaises(StageError):
                require_approval(project, store, "claims")

    def test_the_command_refuses_without_a_terminal(self):
        with tempfile.TemporaryDirectory() as tmp:
            Project.init(Path(tmp) / "p", title="t")
            done = subprocess.run([sys.executable, "-m", "r2v", "--project", str(Path(tmp) / "p"),
                                   "approve", "claims", "--by", "bot"], capture_output=True,
                                  text=True, stdin=subprocess.DEVNULL,
                                  env={**os.environ, "PYTHONPATH": "src"})
            self.assertNotEqual(done.returncode, 0)
            self.assertIn("terminal", done.stdout + done.stderr)


class ActSceneTests(unittest.TestCase):
    def _storyboard(self, spec):
        return {"scenes": [{"id": "s01", "duration_s": 1, "visual_kind": "diagram", "content": {
            "act_spec": spec, "act_narration": "n.json"}}]}

    def test_a_declared_act_is_expanded_timed_and_its_text_collected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copy("specs/learning-world.spec.json", root / "a.json")
            shutil.copy("examples/learning-world/narration-timed.json", root / "n.json")
            entry = prepare_acts(self._storyboard("a.json"), root, root / "out")["scenes"][0]
            self.assertAlmostEqual(entry["duration_s"], 19.833, places=2)
            self.assertTrue(entry["content"]["act_text"])
            self.assertTrue(Path(entry["content"]["act_file"]).is_file())

    def test_an_act_outside_the_project_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(StageError):
                prepare_acts(self._storyboard("../../etc/passwd"), Path(tmp), Path(tmp) / "out")


class CaptionTests(unittest.TestCase):
    def test_long_narration_becomes_short_cues_inside_the_scene(self):
        text = "The first person can be born on any day. " * 6
        cues = split_cue(text, 10.0, 30.0)
        self.assertTrue(all(len(c["text"]) <= 84 for c in cues))
        self.assertEqual(" ".join(c["text"] for c in cues), " ".join(text.split()))
        self.assertAlmostEqual(cues[0]["start_s"], 10.0)
        self.assertAlmostEqual(cues[-1]["end_s"], 30.0, places=2)


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg required")
class BackgroundColourTest(unittest.TestCase):
    def _clip(self, colour: str) -> str:
        path = Path(self.temp.name) / f"{colour}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                        f"color=c=0x{colour}:s=160x90:r=5:d=0.6", "-pix_fmt", "yuv420p",
                        str(path)], check=True)
        return str(path)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def test_one_flat_wrong_colour_is_not_the_ground(self):
        from r2v.modules.video.background import sample_background
        result = sample_background(self._clip("0C1013"), "#F4F1EA")
        self.assertFalse(result["pass"])
        self.assertFalse(result["strict"])

    def test_the_intended_colour_still_passes(self):
        from r2v.modules.video.background import sample_background
        self.assertTrue(sample_background(self._clip("F4F1EA"), "#F4F1EA")["pass"])


class RecordedVoiceTest(unittest.TestCase):
    SCRIPT = {"scenes": [{"id": "s01", "narration": "First words."}]}

    def setUp(self):
        from r2v.modules.audio import build_provider
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name) / "voice"
        self.provider = build_provider("recorded", Config(json.loads(json.dumps(DEFAULTS))))

    def test_missing_audio_is_listed_and_the_text_is_written(self):
        with self.assertRaisesRegex(StageError, "s01: no audio yet"):
            self.provider.prepare(self.SCRIPT, self.folder)
        self.assertEqual((self.folder / "s01.txt").read_text(), "First words.\n")

    def test_an_old_take_is_not_used_for_new_words(self):
        self.folder.mkdir()
        take = self.folder / "s01.wav"
        take.write_bytes(b"x")
        os.utime(take, (1_000_000, 1_000_000))
        self.provider.prepare(self.SCRIPT, self.folder)
        changed = {"scenes": [{"id": "s01", "narration": "Other words."}]}
        with self.assertRaisesRegex(StageError, "older than the text"):
            self.provider.prepare(changed, self.folder)
