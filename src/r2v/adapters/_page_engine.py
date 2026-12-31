"""Shared behaviour for engines that are "a build script plus an HTML page".

Anima, Anatomy, Factory and Teardown all work this way: an agent writes a module
against their kit, ``node build.mjs`` emits one self-contained page, and the page
is captured. The differences are the command and the directory, so they live in
one class and each engine supplies those two facts.

None of these four is installed in this repository's CI. Their commands come from
the projects' own documentation and the studio's verified invocations, and they
are marked unverified wherever they appear. ``probe`` refuses honestly rather
than failing at render time.
"""
from __future__ import annotations

import re
import shutil
import time
from pathlib import Path

from ..core.media import run
from .base import (Capabilities, EnginePlan, ProbeResult, RenderContext, RenderResult,
                   scene_content, scene_duration, scene_kind)
from .capture import capture_page


# A template names a build module inside the engine's own checkout: a plain
# relative path, no traversal, no absolute path, nothing that a shell or a glob
# could reinterpret. It is interpolated into a build command, so it is the one
# scene field that reaches an executable.
TEMPLATE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_./-]*$")


def validate_template(template: str) -> str:
    text = str(template)
    if not TEMPLATE_RE.match(text) or ".." in text or text.startswith("/"):
        raise ValueError(
            f"content.template {text!r} is not a relative module path inside the engine "
            f"checkout (letters, digits, _ . / - only, no .. and no leading /)"
        )
    return text


class PageEngineAdapter:
    """Subclasses set ``id``, ``capabilities``, ``env_var``, ``marker``, ``kinds_ok``."""

    id = "page-engine"
    capabilities = Capabilities(kinds=(), transparency=False, video_out=False,
                                deterministic=False, licence="MIT")
    env_var = ""
    marker = ""          # a path inside the engine root that must exist
    build_cmd: tuple[str, ...] = ()
    page_hint = "index.html"

    def __init__(self, config=None):
        self.config = config
        root = config.engine_root(self.id) if config and hasattr(config, "engine_root") else None
        self.root = Path(root) if root else None

    def probe(self) -> ProbeResult:
        if not self.root:
            return ProbeResult.absent(
                f"{self.id} not found: set {self.env_var} to a checkout of the engine"
            )
        if not (self.root / self.marker).exists():
            return ProbeResult.unusable(f"{self.root} does not look like {self.id} ({self.marker} missing)")
        if not shutil.which("node"):
            return ProbeResult.absent("node is not on PATH")
        return ProbeResult.usable(reason=f"build script at {self.root / self.build_cmd[-1]}")

    def plan(self, scene: dict, identity: dict) -> EnginePlan:
        kind = scene_kind(scene)
        if kind not in self.capabilities.kinds:
            return EnginePlan.refuse(f"kind {kind!r} is outside what this engine draws")
        if scene_duration(scene) <= 0:
            return EnginePlan.refuse("scene has no duration")
        if not scene_content(scene).get("template"):
            return EnginePlan.refuse(
                "this engine is driven by a build module; the scene must name one in "
                "content.template (an example directory or a generated module)"
            )
        return EnginePlan(True, "build a page from the template, then capture it")

    def render(self, scene: dict, ctx: RenderContext) -> RenderResult:
        content = scene_content(scene)
        template = validate_template(content["template"])
        workdir = Path(ctx.workdir) / scene["id"]
        workdir.mkdir(parents=True, exist_ok=True)
        cmd = [part.format(template=template) for part in self.build_cmd]
        started = time.time()
        # A build that fails must stop the scene: the old code ignored the exit
        # status and then captured the newest HTML it could find anywhere in the
        # checkout, which is a stale page wearing this scene's name.
        build = run(cmd, cwd=str(self.root), timeout=1800, check=True)
        page = self._find_page(workdir, started)
        if page is None:
            raise RuntimeError(
                f"{self.id} build produced no page for {template} after it started. "
                f"stdout: {(build.stdout or '')[-400:]} stderr: {(build.stderr or '')[-400:]}"
            )
        duration = scene_duration(scene)
        frames = max(1, int(round(duration * ctx.fps)))
        frames_dir = workdir / "frames"
        report = capture_page(page, frames_dir, frames=frames, fps=ctx.fps,
                              width=ctx.width, height=ctx.height, alpha=True, seek=False,
                              clean=True, chrome=ctx.extra.get("chrome"))
        from .svg import _encode_alpha_video
        clip = Path(ctx.media_dir) / f"{scene['id']}-{self.id}.mov"
        _encode_alpha_video(frames_dir, ctx.fps, clip)
        return RenderResult(
            scene_id=scene["id"], engine=self.id, clip=str(clip), alpha=True,
            duration_s=round(report["frames"] / ctx.fps, 3), frames=report["frames"],
            log=f"built {template}, captured {report['frames']} frames",
            facts={"template": template, "page": str(page),
                   "note": "wall-clock capture: these engines own no seek clock"},
            workdir=str(workdir),
        )

    def _find_page(self, workdir: Path, since: float = 0.0) -> Path | None:
        """The page this build just wrote, and nothing older."""
        if not self.root:
            return None
        found = [path for base in (workdir, self.root)
                 for path in base.rglob(self.page_hint)
                 if path.stat().st_mtime >= since]
        if not found:
            return None
        return max(found, key=lambda path: path.stat().st_mtime)
