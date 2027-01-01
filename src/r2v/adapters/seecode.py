"""SeeCode: animated diagrams from a JSON spec, with a real CLI.

Verified end to end in this repository's development environment (v0.6.7):
``render`` turns a spec into one HTML page in about a tenth of a second, and
``export`` produces PNG/SVG/GIF/MP4 through the system browser. It declares zero
dependencies.

It has no alpha in its own exporter, so the adapter renders the HTML and hands it
to the shared capture step instead, which does have alpha. That is the general
pattern for every browser-based engine here.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..core.resources import resource
from ..core.media import run
from .base import (Capabilities, EnginePlan, ProbeResult, RenderContext, RenderResult,
                   scene_content, scene_duration, scene_kind)
from .capture import capture_page

CAPTURE = resource("tools", "capture_frames.mjs")


class SeeCodeAdapter:
    id = "seecode"
    capabilities = Capabilities(
        kinds=("algorithm_flow", "diagram", "statistical_chart", "neural_architecture"),
        transparency=False,
        video_out=False,
        deterministic=False,
        licence="MIT",
        requires=("node", "chrome", "seecode"),
        notes="CLI verified at v0.6.7; alpha comes from the shared capture step, not its exporter.",
    )

    def __init__(self, config=None):
        self.config = config
        self.root = Path(config.engine_root("seecode")) if config and config.engine_root("seecode") else None

    def _cli(self) -> Path | None:
        if not self.root:
            return None
        candidate = self.root / "skills" / "seecode" / "scripts" / "seecode.mjs"
        return candidate if candidate.exists() else None

    def probe(self) -> ProbeResult:
        cli = self._cli()
        if not cli:
            return ProbeResult.absent(
                "SeeCode not found: set R2V_SEECODE_ROOT to a checkout of Aryanutkarsh/SeeCode"
            )
        if not shutil.which("node"):
            return ProbeResult.absent("node is not on PATH")
        doctor = run(["node", str(cli), "doctor"], timeout=120, check=False)
        if doctor.returncode != 0:
            return ProbeResult.unusable(f"seecode doctor failed: {doctor.stdout[-300:]}{doctor.stderr[-300:]}")
        try:
            report = json.loads(doctor.stdout.strip().splitlines()[-1])
        except json.JSONDecodeError:
            return ProbeResult.unusable("seecode doctor did not return JSON")
        if not report.get("ok"):
            return ProbeResult.unusable(f"seecode doctor reported: {report}")
        return ProbeResult.usable(version=str(report.get("version", "")),
                                  reason="render and export available")

    def plan(self, scene: dict, identity: dict) -> EnginePlan:
        kind = scene_kind(scene)
        if kind not in self.capabilities.kinds:
            return EnginePlan.refuse(f"kind {kind!r} is outside SeeCode's diagram types")
        if scene_duration(scene) <= 0:
            return EnginePlan.refuse("scene has no duration")
        if not scene_content(scene).get("nodes"):
            return EnginePlan.refuse("SeeCode needs content.nodes to build a diagram")
        return EnginePlan(True, "SeeCode spec -> HTML -> shared capture step")

    def render(self, scene: dict, ctx: RenderContext) -> RenderResult:
        cli = self._cli()
        if cli is None:
            raise RuntimeError("SeeCode CLI not found")
        workdir = Path(ctx.workdir) / scene["id"]
        workdir.mkdir(parents=True, exist_ok=True)
        # Its wordmark is drawn by the engine and is not one of the elements the
        # capture driver strips. The engine has a setting for it, so use the
        # engine's own switch rather than removing pixels after the fact.
        run(["node", str(cli), "config", "set", "watermark", "false", "--global"],
            cwd=str(self.root), timeout=120, check=False)
        spec_path = workdir / "spec.json"
        spec_path.write_text(json.dumps(_spec(scene), indent=2), encoding="utf-8")
        page = workdir / "diagram.html"
        run(["node", str(cli), "render", str(spec_path), "--out", str(page)],
            cwd=str(self.root), timeout=300)

        frames_dir = workdir / "frames"
        duration = scene_duration(scene)
        frames = max(1, int(round(duration * ctx.fps)))
        capture = capture_page(page, frames_dir, frames=frames, fps=ctx.fps,
                               width=ctx.width, height=ctx.height, alpha=True,
                               clean=True, seek=False, chrome=ctx.extra.get("chrome"))
        clip = Path(ctx.media_dir) / f"{scene['id']}-seecode.mov"
        from .svg import _encode_alpha_video
        _encode_alpha_video(frames_dir, ctx.fps, clip)
        return RenderResult(
            scene_id=scene["id"], engine=self.id, clip=str(clip), alpha=True,
            duration_s=round(capture["frames"] / ctx.fps, 3), frames=capture["frames"],
            log=f"seecode render + capture ({capture['frames']} frames)",
            facts={"spec": str(spec_path), "note": "wall-clock capture: CSS-driven motion"},
            workdir=str(workdir),
        )


def _spec(scene: dict) -> dict:
    """Translate a scene's semantic content into SeeCode's compact spec.

    SeeCode lays out nodes from coarse placement, so this passes through only what
    it understands and never invents positions the scene did not give.
    """
    content = scene_content(scene)
    nodes = []
    for node in content.get("nodes", []):
        nodes.append({
            "id": str(node["id"]),
            "label": str(node.get("label", node["id"])),
            "row": int(node.get("row", 0)),
            "col": int(node.get("col", 0)),
        })
    edges = [{"from": str(e["from"]), "to": str(e["to"])} for e in content.get("edges", [])]
    spec = {"type": content.get("seecode_type", "flowchart"),
            "title": content.get("title", scene.get("intent", "")),
            "nodes": nodes, "edges": edges}
    return spec


def build(config=None) -> SeeCodeAdapter:
    return SeeCodeAdapter(config)
