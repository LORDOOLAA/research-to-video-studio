"""A reference engine that needs nothing but ffmpeg.

It exists for three reasons: the test suite must be able to render a real video
on a machine with no visual engines installed; the pipeline's plumbing (timing,
compositing, assembly, sync) can be exercised without a 3D scene; and a new
adapter has a worked example of the contract that is small enough to read in one
sitting.

It draws a ground, a moving accent bar whose speed is set by the scene's
``content.speed``, and one labelled block per ``content.marks`` entry. It is not
a production engine and does not pretend to be: ``facts`` reports exactly where
it drew, so QA has something to check.
"""
from __future__ import annotations

from pathlib import Path

from ..core.media import run
from .base import (Capabilities, EnginePlan, ProbeResult, RenderContext, RenderResult,
                   scene_content, scene_duration)


class MockAdapter:
    id = "mock"
    capabilities = Capabilities(
        kinds=("text_card", "statistical_chart", "diagram", "algorithm_flow",
               "math_derivation", "neural_architecture", "mechanical_system",
               "manufacturing_line", "molecular_mechanism", "footage"),
        transparency=False,
        video_out=True,
        deterministic=True,
        licence="MIT",
        requires=("ffmpeg",),
        notes="Reference engine for tests and for a first end-to-end run. Draws geometry, not type.",
    )

    def __init__(self, config=None):
        self.config = config

    def probe(self) -> ProbeResult:
        from ..core.media import have_ffmpeg
        if not have_ffmpeg():
            return ProbeResult.absent("ffmpeg is not on PATH")
        return ProbeResult.usable(reason="ffmpeg is available")

    def plan(self, scene: dict, identity: dict) -> EnginePlan:
        if scene_duration(scene) <= 0:
            return EnginePlan.refuse("scene has no duration")
        return EnginePlan(True, "ffmpeg lavfi: ground, moving accent bar, one block per mark")

    def render(self, scene: dict, ctx: RenderContext) -> RenderResult:
        duration = scene_duration(scene)
        content = scene_content(scene)
        out = Path(ctx.media_dir) / f"{scene['id']}-mock.mp4"
        out.parent.mkdir(parents=True, exist_ok=True)
        accent = content.get("accent") or ctx.identity.get("accent", "#5BC8AF").lstrip("#")
        ground = ctx.ground.lstrip("#")
        speed = float(content.get("speed", 0.12))
        bar_w = int(ctx.width * 0.08)
        travel = ctx.width + bar_w
        x_expr = f"mod(t*{speed:.4f}*{travel},{travel})-{bar_w}"

        marks = content.get("marks") or []
        filters = [
            f"drawbox=x='{x_expr}':y={int(ctx.height * 0.42)}:w={bar_w}:h={int(ctx.height * 0.16)}:"
            f"color=0x{accent}@1:t=fill"
        ]
        for index, mark in enumerate(marks[:4]):
            top = int(ctx.height * (0.66 + 0.06 * index))
            width = int(ctx.width * min(0.7, 0.08 + 0.06 * len(str(mark))))
            filters.append(
                f"drawbox=x={int(ctx.width * 0.1)}:y={top}:w={width}:h={max(6, ctx.height // 60)}:"
                f"color=0x{ctx.identity.get('ink', '#EDEFF2').lstrip('#')}@0.85:t=fill"
            )

        run(["ffmpeg", "-v", "error", "-y",
             "-f", "lavfi", "-i",
             f"color=c=0x{ground}:s={ctx.width}x{ctx.height}:r={ctx.fps}:d={duration:.3f}",
             "-vf", ",".join(filters),
             "-c:v", "libx264", "-preset", ctx.preset, "-crf", str(ctx.crf),
             "-pix_fmt", "yuv420p", str(out)])

        frames = int(round(duration * ctx.fps))
        return RenderResult(
            scene_id=scene["id"],
            engine=self.id,
            clip=str(out),
            alpha=False,
            duration_s=round(duration, 3),
            frames=frames,
            log="lavfi render",
            facts={"marks": marks, "bar_speed": speed,
                   "bar_box": [int(ctx.width * 0.1), int(ctx.height * 0.42), bar_w, int(ctx.height * 0.16)]},
            workdir=str(ctx.workdir),
        )


def build(config=None) -> MockAdapter:
    return MockAdapter(config)
