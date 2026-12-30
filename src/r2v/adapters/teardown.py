"""Teardown: 3D machines, and the capture harness this project's capture step learns from.

Teardown documents the contract the whole framework standardises on: a page that
exposes ``window.seek(seconds)`` can be stepped frame by frame. Where Teardown is
installed, its own capture script is used (it also builds the procedural score);
where it is not, this adapter reports itself absent.

Unverified in this repository's CI, and its capture path additionally needs
Playwright and a Chromium download.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from ..core.media import run
from .base import (Capabilities, EnginePlan, ProbeResult, RenderContext, RenderResult,
                   scene_content, scene_duration, scene_kind)
from .capture import capture_page


class TeardownAdapter:
    id = "teardown"
    capabilities = Capabilities(
        kinds=("mechanical_system",),
        transparency=False, video_out=True, deterministic=True, licence="MIT",
        requires=("node", "chrome", "playwright", "teardown"),
        notes="window.seek(t) contract. Its own capture script needs Playwright.",
    )

    def __init__(self, config=None):
        self.config = config
        root = config.engine_root("teardown") if config and hasattr(config, "engine_root") else None
        self.root = Path(root) if root else None

    def probe(self) -> ProbeResult:
        if not self.root:
            return ProbeResult.absent(
                "teardown not found: set R2V_TEARDOWN_ROOT to a checkout of elvarofficial/teardown"
            )
        if not (self.root / "sims" / "build.mjs").exists():
            return ProbeResult.unusable(f"{self.root} does not look like teardown (sims/build.mjs missing)")
        if not shutil.which("node"):
            return ProbeResult.absent("node is not on PATH")
        return ProbeResult.usable(reason="build.mjs and capture.mjs present")

    def plan(self, scene: dict, identity: dict) -> EnginePlan:
        if scene_kind(scene) != "mechanical_system":
            return EnginePlan.refuse("teardown renders machines, not other kinds")
        if scene_duration(scene) <= 0:
            return EnginePlan.refuse("scene has no duration")
        if not scene_content(scene).get("template"):
            return EnginePlan.refuse("teardown needs content.template naming a sim")
        return EnginePlan(True, "build the sim page, then capture it frame by frame")

    def render(self, scene: dict, ctx: RenderContext) -> RenderResult:
        template = str(scene_content(scene)["template"])
        workdir = Path(ctx.workdir) / scene["id"]
        workdir.mkdir(parents=True, exist_ok=True)
        build = run(["node", "sims/build.mjs", template], cwd=str(self.root), timeout=1800, check=False)
        pages = sorted((self.root / "teardown-out" / "dist").glob("*.html"))
        if not pages:
            raise RuntimeError(f"teardown build produced no page: {build.stderr[-400:]}")
        page = pages[-1]
        duration = scene_duration(scene)
        frames = max(1, int(round(duration * ctx.fps)))
        report = capture_page(page, workdir / "frames", frames=frames, fps=ctx.fps,
                              width=ctx.width, height=ctx.height, alpha=True, seek=True,
                              chrome=ctx.extra.get("chrome"))
        from .svg import _encode_alpha_video
        clip = Path(ctx.media_dir) / f"{scene['id']}-teardown.mov"
        _encode_alpha_video(workdir / "frames", ctx.fps, clip)
        return RenderResult(
            scene_id=scene["id"], engine=self.id, clip=str(clip), alpha=True,
            duration_s=round(report["frames"] / ctx.fps, 3), frames=report["frames"],
            log=f"built {template}, seek-captured {report['frames']} frames",
            facts={"template": template, "page": str(page)},
            workdir=str(workdir),
        )


def build(config=None) -> TeardownAdapter:
    return TeardownAdapter(config)
