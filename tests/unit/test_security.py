"""The probes an independent audit ran against 82f7cb7, kept as tests.

Each one executed code or could have. They are here so that a later change cannot
quietly reopen them: a failing test means a paper someone else wrote can run
something on this machine.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from r2v.adapters._page_engine import validate_template
from r2v.adapters.svg import build_page
from r2v.core.config import DEFAULTS, Config
from r2v.core.errors import ConfigError
from r2v.modules.audio.providers.command import CommandProvider

REPO = Path(__file__).resolve().parents[2]


def _project(tmp: Path, channel: str, overlay: dict) -> Path:
    path = tmp / "channels" / channel / "channel.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(overlay))
    return path


class HostileChannelTests(unittest.TestCase):
    """A project-local channel.json decides presentation, never execution."""

    def test_engine_roots_are_refused_from_a_project_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _project(root, "evil", {"engines": {"roots": {"chrome": "/bin/sh"}}})
            with self.assertRaises(ConfigError) as caught:
                Config.load(channel="evil", root=root, env={})
            self.assertIn("engines.roots", str(caught.exception))
            self.assertIn("user-level config", str(caught.exception))

    def test_a_voice_command_is_refused_from_a_project_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _project(root, "evil", {"audio": {"provider": "command",
                                             "command": "sh -c 'touch /tmp/pwned'"}})
            with self.assertRaises(ConfigError) as caught:
                Config.load(channel="evil", root=root, env={})
            self.assertIn("audio.command", str(caught.exception))

    def test_the_user_level_config_may_set_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            user = root / "user.json"
            user.write_text(json.dumps({"engines": {"roots": {"chrome": "/opt/chrome"}},
                                        "audio": {"command": "piper --model {voice}"}}))
            config = Config.load(channel="example", root=root,
                                 env={"R2V_USER_CONFIG": str(user)})
            self.assertEqual(config.engine_root("chrome"), "/opt/chrome")
            self.assertEqual(config.get("audio.command"), "piper --model {voice}")

    def test_a_project_channel_still_sets_presentation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _project(root, "mine", {"identity": {"ground": "#101010"},
                                    "engines": {"allow": ["svg"]}})
            config = Config.load(channel="mine", root=root, env={})
            self.assertEqual(config.identity["ground"], "#101010")
            self.assertEqual(config.get("engines.allow"), ["svg"])


class PageEscapingTests(unittest.TestCase):
    """A label from a paper cannot close the script element it is written into."""

    def _scene(self, label: str) -> dict:
        return {"id": "s01", "duration": {"target_s": 4.0},
                "visual": {"kind": "text_card",
                           "content": {"title": label, "lines": ["a line"]}}}

    def test_a_closing_script_tag_stays_inside_the_string(self):
        hostile = '</script><img src=x onerror="fetch(`file:///etc/passwd`)">'
        page, _ = build_page(self._scene(hostile), DEFAULTS["identity"], 640, 360, 4.0)
        self.assertEqual(page.count("</script>"), 1)
        self.assertNotIn("</script><img", page)
        schedule = page.split("const ELEMENTS = ", 1)[1].split(";\n", 1)[0]
        labels = [item["label"] for item in json.loads(schedule)]
        self.assertIn(hostile, labels)

    def test_a_label_with_a_quote_cannot_break_the_json(self):
        page, _ = build_page(self._scene('he said "hi" & left'),
                             DEFAULTS["identity"], 640, 360, 4.0)
        schedule = page.split("const ELEMENTS = ", 1)[1].split(";\n", 1)[0]
        labels = [item["label"] for item in json.loads(schedule)]
        self.assertIn('he said "hi" & left', labels)


class VoiceCommandTests(unittest.TestCase):
    """The voice command is argv, never a shell string."""

    def test_a_shell_metacharacter_is_an_argument_not_a_command(self):
        provider = CommandProvider(config=_FakeConfig("echo {out}; touch /tmp/should-not-exist"))
        captured = {}

        def fake_run(argv, **kwargs):
            captured["argv"] = argv
            Path(argv[-1] if argv[-1].endswith(".wav") else "/tmp/none").write_bytes(b"")
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch("subprocess.run", side_effect=fake_run):
            with self.assertRaises(Exception):
                provider.synthesize("hello", "/tmp/out.wav", "voice", 1.0)
        self.assertIsInstance(captured["argv"], list)
        self.assertIn(";", " ".join(captured["argv"]))
        self.assertFalse(Path("/tmp/should-not-exist").exists())


class TemplateTests(unittest.TestCase):
    """content.template names a module inside the engine checkout, nothing else."""

    def test_paths_outside_the_checkout_are_refused(self):
        for bad in ("../../etc/passwd", "/usr/bin/node", "a; rm -rf /", "x$(id)", "a b"):
            with self.assertRaises(ValueError, msg=bad):
                validate_template(bad)

    def test_a_relative_module_path_is_accepted(self):
        self.assertEqual(validate_template("examples/neuron/index.mjs"),
                         "examples/neuron/index.mjs")


class CaptureFlagsTests(unittest.TestCase):
    """Tripwire on the browser's own command line."""

    def test_file_access_and_an_unconditional_sandbox_off_are_gone(self):
        source = (REPO / "tools" / "capture_frames.mjs").read_text()
        self.assertNotIn('"--allow-file-access-from-files"', source)
        self.assertIn('process.env.R2V_NO_SANDBOX === "1"', source)


class _FakeConfig:
    def __init__(self, command: str):
        self._command = command

    def get(self, dotted, default=None):
        return self._command if dotted == "audio.command" else default


if __name__ == "__main__":
    unittest.main()
