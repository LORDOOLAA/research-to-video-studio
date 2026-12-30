"""Core: schema validation, configuration layering, artifacts, small utilities."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.support import REPO, config

from r2v.core.artifacts import ArtifactStore
from r2v.core.config import Config
from r2v.core.errors import ArtifactError, ConfigError, SchemaError
from r2v.core.jsonschema_lite import validate
from r2v.core.util import deep_merge, dig, srt_timestamp


class SchemaLiteTests(unittest.TestCase):
    def test_accepts_a_valid_object(self):
        schema = {"type": "object", "required": ["a"],
                  "properties": {"a": {"type": "integer", "minimum": 1}}}
        self.assertEqual(validate({"a": 2}, schema), [])

    def test_rejects_wrong_type_and_reports_the_path(self):
        schema = {"type": "object", "properties": {"a": {"type": "integer"}}}
        problems = validate({"a": "x"}, schema)
        self.assertTrue(any("$.a" in problem for problem in problems))

    def test_bool_is_not_an_integer(self):
        self.assertTrue(validate(True, {"type": "integer"}))

    def test_rejects_missing_required_and_extra_properties(self):
        schema = {"type": "object", "required": ["a"], "additionalProperties": False,
                  "properties": {"a": {"type": "string"}}}
        problems = validate({"b": 1}, schema)
        self.assertTrue(any("missing required property 'a'" in p for p in problems))
        self.assertTrue(any("unexpected property 'b'" in p for p in problems))

    def test_enum_constraints_and_uniqueness(self):
        schema = {"type": "array", "items": {"enum": ["x", "y"]}, "uniqueItems": True}
        self.assertTrue(validate(["x", "z"], schema))
        self.assertTrue(validate(["x", "x"], schema))
        self.assertEqual(validate(["x", "y"], schema), [])

    def test_one_of(self):
        schema = {"oneOf": [{"type": "string"}, {"type": "integer"}]}
        self.assertEqual(validate("a", schema), [])
        self.assertTrue(validate(1.5, schema))


class ConfigTests(unittest.TestCase):
    def test_defaults_and_channel_override(self):
        base = Config.load(channel="example", root=REPO)
        self.assertEqual(base.get("video.width"), 1920)
        # Compare against the channel file rather than a literal: a literal here
        # silently rots the moment the example channel is restyled, and it did.
        channel = json.loads((REPO / "channels" / "example" / "channel.json").read_text())
        self.assertEqual(base.identity["ground"], channel["identity"]["ground"])

    def test_env_override_is_typed(self):
        cfg = Config.load(channel="example", root=REPO, env={"R2V_VIDEO_WIDTH": "1280"})
        self.assertEqual(cfg.get("video.width"), 1280)
        self.assertIsInstance(cfg.get("video.width"), int)

    def test_cli_overrides_win(self):
        cfg = Config.load(channel="example", root=REPO, overrides={"video.fps": 24})
        self.assertEqual(cfg.get("video.fps"), 24)

    def test_unknown_channel_names_the_missing_file(self):
        with self.assertRaises(ConfigError) as caught:
            Config.load(channel="nope", root=REPO)
        self.assertIn("channels/nope", str(caught.exception))

    def test_rejects_odd_dimensions_and_bad_colour(self):
        with self.assertRaises(ConfigError):
            Config.load(channel="example", root=REPO, overrides={"video.width": 1919})
        with self.assertRaises(ConfigError):
            Config.load(channel="example", root=REPO,
                        overrides={"identity.ground": "black"})


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        from r2v.core.project import Project
        self.project = Project.init(self.root, channel="example")
        self.store = ArtifactStore(self.project, REPO / "schemas")

    def tearDown(self):
        self._tmp.cleanup()

    def test_round_trip_and_envelope(self):
        data = {"query": "q", "count": 0, "candidates": []}
        self.store.write("candidates", data)
        self.assertEqual(self.store.read("candidates"), data)
        self.assertEqual(self.store.envelope("candidates")["schema"], "r2v/candidates@1")

    def test_invalid_artifact_is_never_written(self):
        with self.assertRaises(SchemaError):
            self.store.write("candidates", {"query": "q"})
        self.assertFalse(self.store.exists("candidates"))

    def test_unknown_schema_version_is_refused(self):
        self.store.write("candidates", {"query": "q", "count": 0, "candidates": []})
        path = self.store.path("candidates")
        envelope = json.loads(path.read_text())
        envelope["schema"] = "r2v/candidates@2"
        path.write_text(json.dumps(envelope))
        with self.assertRaises(ArtifactError):
            self.store.read("candidates")


class UtilTests(unittest.TestCase):
    def test_deep_merge_replaces_lists(self):
        merged = deep_merge({"a": {"b": [1, 2]}}, {"a": {"b": [3]}})
        self.assertEqual(merged["a"]["b"], [3])

    def test_dig_returns_default(self):
        self.assertEqual(dig({"a": {"b": 1}}, "a.c", "fallback"), "fallback")

    def test_srt_timestamp(self):
        self.assertEqual(srt_timestamp(3661.5), "01:01:01,500")
        self.assertEqual(srt_timestamp(-1), "00:00:00,000")


if __name__ == "__main__":
    unittest.main()
