"""A storyboard scene that is an act: declared in a spec, expanded and captured here.

A storyboard scene asks for one with::

    "content": {"act_spec": "acts/x.spec.json", "act_narration": "acts/x.narration.json"}

Both paths are inside the project. ``prepare_acts`` expands the spec when scenes are
built, so every check the spec system has runs then; the text the act puts on screen
goes into the scene, where the claims ledger is checked against it like any other.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from ..core.errors import StageError
from ..core.media import probe_video
from ..core.util import atomic_write_json, read_json
from ..spec.build import expand, load
from .act import format_number, render_act
from .base import Capabilities, EnginePlan, ProbeResult, RenderContext, RenderResult, scene_content


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _inside(root: Path, named: str) -> Path:
    path = (root / named).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise StageError(f"an act file has to be a file inside the project, not {named[:80]!r}")
    return path


def shown_text(act: dict) -> list[str]:
    """Every string the act's text objects put on screen, as a viewer reads it.

    A number that counts up is read where it ends; the values it passes through are
    not separate assertions.
    """
    shown: list[str] = []
    for obj in act.get("objects") or []:
        if obj.get("type") != "text":
            continue
        values = [obj.get("text")]
        keys = [key for key in obj.get("keys") or [] if "text" in key]
        if keys:
            values.append(keys[-1]["text"])
        for value in values:
            if value in (None, ""):
                continue
            text = format_number(value, obj["format"]) if obj.get("format") else str(value)
            if text not in shown:
                shown.append(text)
    return shown


def prepare_acts(storyboard: dict, root: Path, out_dir: Path) -> dict:
    """A copy of the storyboard with every act scene expanded and timed."""
    scenes = []
    for entry in storyboard.get("scenes") or []:
        content = entry.get("content") or {}
        if "act_spec" not in content:
            scenes.append(entry)
            continue
        spec = _inside(root, str(content["act_spec"]))
        narration = _inside(root, str(content.get("act_narration", "")))
        try:
            act = expand(load(spec), load(narration))
        except Exception as exc:  # noqa: BLE001 - every refusal names its scene
            raise StageError(f"{entry['id']}: the act was refused: {exc}") from exc
        expanded = Path(out_dir) / f"{entry['id']}.act.json"
        expanded.parent.mkdir(parents=True, exist_ok=True)
        atomic_write_json(expanded, act)
        scenes.append({**entry, "duration_s": float(act["duration_s"]), "content": {
            **content, "act_file": str(expanded), "act_sha256": _sha(expanded),
            "act_spec_sha256": _sha(spec), "act_narration_sha256": _sha(narration),
            "act_text": shown_text(act)}})
    return {**storyboard, "scenes": scenes}


class ActAdapter:
    id = "act"
    capabilities = Capabilities(
        kinds=("math_derivation", "algorithm_flow", "molecular_mechanism", "mechanical_system",
               "manufacturing_line", "statistical_chart", "neural_architecture", "diagram",
               "text_card"),
        transparency=False,
        video_out=True,
        deterministic=True,
        licence="MIT",
        requires=("node", "chrome", "ffmpeg"),
        notes="Renders a declared act. Only for scenes that name an act_spec.",
    )

    def __init__(self, config=None):
        self.config = config

    def probe(self) -> ProbeResult:
        from .svg import SvgAdapter
        return SvgAdapter(self.config).probe()

    def plan(self, scene: dict, identity: dict) -> EnginePlan:
        if not scene_content(scene).get("act_file"):
            return EnginePlan.refuse("the scene declares no act")
        return EnginePlan(True, "declared act, captured frame by frame")

    def render(self, scene: dict, ctx: RenderContext) -> RenderResult:
        from .svg import _encode_alpha_video

        content = scene_content(scene)
        expanded = Path(content["act_file"])
        if not expanded.is_file() or _sha(expanded) != content["act_sha256"]:
            raise RuntimeError("the expanded act changed: run `r2v scenes build` again")
        root = Path(ctx.workdir).parents[2]  # <project>/.r2v/render/<scene>
        for name in ("act_spec", "act_narration"):
            if _sha(_inside(root, content[name])) != content[f"{name}_sha256"]:
                raise RuntimeError(f"{content[name]} changed: run `r2v scenes build` again")
        workdir = Path(ctx.workdir) / "act"
        shutil.rmtree(workdir, ignore_errors=True)
        act = read_json(expanded)
        report = render_act(act, ctx.identity, workdir, fps=ctx.fps, width=ctx.width,
                            height=ctx.height, chrome=ctx.extra.get("chrome"))
        clip = Path(ctx.media_dir) / f"{scene['id']}-act.mov"
        _encode_alpha_video(workdir / "frames", ctx.fps, clip)
        info = probe_video(clip)
        return RenderResult(
            scene_id=scene["id"], engine=self.id, clip=str(clip), alpha=False,
            duration_s=info["duration_s"], frames=report["frames"],
            log=f"captured {report['frames']} frames of the act",
            facts={"clipped": report["clipped"], "clamped": report["clamped"]},
            workdir=str(workdir))


def build(config=None) -> ActAdapter:
    return ActAdapter(config)
