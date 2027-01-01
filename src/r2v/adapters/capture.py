"""The shared capture step, in Python.

Every browser-based engine ends here: a page plus a frame count becomes a folder
of PNGs with alpha. The Node driver does the work; this wrapper is the only place
that knows its flags, so an adapter never builds a command line by hand.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from ..core.resources import resource
from ..core.media import MediaError, run

CAPTURE = resource("tools", "capture_frames.mjs")


def capture_timeout(frames: int) -> int:
    """Seconds to allow: generous per frame, but not an hour for a hung browser."""
    named = os.environ.get("R2V_CAPTURE_TIMEOUT", "").strip()
    return int(named) if named.isdigit() else 300 + frames * 3


def capture_page(page: str | Path, out_dir: str | Path, frames: int, fps: int,
                 width: int, height: int, alpha: bool = True, seek: bool = True,
                 clean: bool = False, select: str = "", trim: float = 0.0,
                 ground: str = "#000000", chrome: str | None = None,
                 settle_ms: int = 1200, start: int = 0,
                 strict_positions: bool = True) -> dict:
    if not shutil.which("node"):
        raise MediaError("node is required for the capture step")
    if not CAPTURE.exists():
        raise MediaError(f"capture driver is missing: {CAPTURE}")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cmd = ["node", str(CAPTURE), str(page), str(out_dir),
           "--frames", str(frames), "--fps", str(fps),
           "--width", str(width), "--height", str(height),
           "--alpha", "1" if alpha else "0", "--seek", "1" if seek else "0",
           "--clean", "1" if clean else "0", "--trim", str(trim),
           "--ground", ground, "--settle", str(settle_ms)]
    if start:
        cmd += ["--start", str(start)]
    if select:
        cmd += ["--select", select]
    if chrome:
        cmd += ["--chrome", chrome]
    proc = run(cmd, timeout=capture_timeout(frames), check=False)
    lines = [line for line in (proc.stdout or "").strip().splitlines() if line.strip()]
    if proc.returncode != 0 or not lines:
        detail = (proc.stdout or "") + (proc.stderr or "")
        raise MediaError(f"capture failed for {page}: {detail[-800:]}")
    report = json.loads(lines[-1])
    if not report.get("ok"):
        raise MediaError(f"capture failed: {report.get('error')}")
    # A frame with an object whose position resolved to nothing is a frame that is
    # missing something, however clean the rest of the report looks. It fails here,
    # naming the objects, unless the caller asked to look at the frame anyway.
    unresolved = report.get("unresolved_ids") or []
    if unresolved and strict_positions:
        raise MediaError(
            f"{len(unresolved)} object(s) resolved to a position that is not a number and "
            f"are not on the frame: {', '.join(unresolved)}. The frame was written to "
            f"{out_dir}; a property that resolves to nothing is a build defect, not a look.")
    return report
