"""Integration: adapters, compositing, narration, assembly and sync, for real.

These tests use ffmpeg and produce actual video files. They skip, with a reason,
when ffmpeg or the browser needed by the SVG engine is missing: a skip that says
why is honest; a test that silently passes without running is not.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.support import HAS_CHROME, HAS_NODE, REPO, config, requires_ffmpeg

from r2v.adapters.base import RenderContext
from r2v.adapters.mock import MockAdapter
from r2v.adapters.svg import SvgAdapter
from r2v.core.media import probe_video
from r2v.modules.audio.providers import build_provider
from r2v.modules.audio.narration import narrate
from r2v.modules.qa.sync import acoustic_offsets, structural_offsets
from r2v.modules.video.assemble import assemble, build_timeline
from r2v.modules.video.composite import composite


def _scene(kind="text_card", duration=2.0, content=None):
    return {"id": "s01", "index": 0, "intent": "test", "narration": "one two three",
            "visual": {"kind": kind, "content": content or {"title": "Hello", "lines": ["World"]}},
            "duration": {"target_s": duration}, "engine": {"id": "mock", "reason": "test"}}


class AdapterTests(unittest.TestCase):
    @requires_ffmpeg
    def test_mock_engine_renders_a_real_clip(self):
        cfg = config()
        with tempfile.TemporaryDirectory() as tmp:
            adapter = MockAdapter(cfg)
            self.assertTrue(adapter.probe().available)
            ctx = RenderContext(workdir=Path(tmp) / "wd", media_dir=Path(tmp) / "media",
                                fps=10, width=320, height=180, ground="#0E1116",
                                identity=cfg.identity)
            result = adapter.render(_scene(duration=1.0), ctx)
            self.assertTrue(result.ok)
            info = probe_video(result.clip)
            self.assertAlmostEqual(info["duration_s"], 1.0, delta=0.2)
            self.assertEqual((info["width"], info["height"]), (320, 180))

    def test_mock_engine_refuses_a_scene_without_duration(self):
        adapter = MockAdapter(config())
        self.assertFalse(adapter.plan(_scene(duration=0.0), config().identity).ok)

    @unittest.skipUnless(HAS_NODE and HAS_CHROME, "node and Chrome are needed for the SVG engine")
    def test_svg_engine_produces_frames_with_alpha(self):
        cfg = config()
        with tempfile.TemporaryDirectory() as tmp:
            adapter = SvgAdapter(cfg)
            probe = adapter.probe()
            self.assertTrue(probe.available, probe.reason)
            ctx = RenderContext(workdir=Path(tmp) / "wd", media_dir=Path(tmp) / "media",
                                fps=10, width=640, height=360, ground="#0E1116",
                                identity=cfg.identity, extra={"chrome": adapter.chrome})
            result = adapter.render(_scene(duration=0.5), ctx)
            self.assertTrue(result.ok)
            self.assertTrue(result.alpha)
            self.assertEqual(result.frames, 5)
            self.assertTrue(Path(result.clip).exists())

    def test_svg_engine_refuses_a_chart_without_a_series(self):
        adapter = SvgAdapter(config())
        plan = adapter.plan(_scene(kind="statistical_chart", content={"title": "x"}),
                            config().identity)
        self.assertFalse(plan.ok)
        self.assertIn("series", plan.why)


@requires_ffmpeg
class MediaPipelineTests(unittest.TestCase):
    def test_composite_paints_the_ground_and_measures_it(self):
        cfg = config()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            adapter = MockAdapter(cfg)
            ctx = RenderContext(workdir=tmp / "wd", media_dir=tmp / "media", fps=10,
                                width=320, height=180, ground=cfg.identity["ground"],
                                identity=cfg.identity)
            result = adapter.render(_scene(duration=1.0), ctx)
            composed = composite([{"scene_id": "s01", "clip": result.clip,
                                   "engine": "mock", "alpha": result.alpha}],
                                 tmp / "flat", cfg)
            self.assertEqual(len(composed), 1)
            check = composed[0]["background_check"]
            self.assertTrue(check["pass"], check)
            self.assertLessEqual(check["delta_from_intent"], 4)

    def test_narration_is_measured_not_estimated(self):
        cfg = config()
        script = {"scenes": [{"id": "s01", "idea": "x", "narration": "one two three four",
                              "pause_after_s": 0.0}]}
        with tempfile.TemporaryDirectory() as tmp:
            provider = build_provider("tone", cfg)
            narration = narrate(script, Path(tmp), provider, cfg)
            segment = narration["segments"][0]
            self.assertTrue(segment["measured"])
            self.assertGreater(segment["duration_s"], 0.5)

    def test_assemble_and_measure_sync_on_a_toned_track(self):
        cfg = config()
        script = {"scenes": [
            {"id": "s01", "idea": "a", "narration": "one two three", "pause_after_s": 0.0},
            {"id": "s02", "idea": "b", "narration": "four five six", "pause_after_s": 0.0},
        ]}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            adapter = MockAdapter(cfg)
            ctx = RenderContext(workdir=tmp / "wd", media_dir=tmp / "media", fps=10,
                                width=320, height=180, ground=cfg.identity["ground"],
                                identity=cfg.identity)
            clips = []
            for index, scene_id in enumerate(("s01", "s02")):
                scene = _scene(duration=1.0)
                scene["id"] = scene_id
                result = adapter.render(scene, ctx)
                clips.append({"scene_id": scene_id, "clip": result.clip,
                              "engine": "mock", "alpha": False})
            composed = composite(clips, tmp / "flat", cfg)
            narration = narrate(script, tmp / "audio", build_provider("tone", cfg), cfg)
            timeline = build_timeline(composed, narration, cfg)
            result = assemble(timeline, narration, script, tmp / "master", cfg, fps=10)

            self.assertTrue(Path(result["master"]).exists())
            self.assertFalse(result["silent_narration"])
            structural = structural_offsets(timeline, narration)
            self.assertLessEqual(structural["worst_ms"], 2.0)
            acoustic = acoustic_offsets(result["master"], narration, timeline)
            self.assertIsNotNone(acoustic["worst_ms"])
            self.assertLessEqual(acoustic["worst_ms"], 60.0)


if __name__ == "__main__":
    unittest.main()
