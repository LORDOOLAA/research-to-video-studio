#!/usr/bin/env python3
"""collect_act.py - put an act under version control without versioning its render.

A render is a derived artifact: it is regenerated from the act's own text and a
manifest that says exactly what the render was built from. So an act is collected
as the small half of a project, and the video stays where it is.

What is copied into the act (all of it text):

  spec/*.json     the project's artifacts: analysis, claims, curriculum,
                  narration, placement, scenes, script, storyboard
  text/**         the publish kit's text: subtitles, chapters, title and
                  description, whatever publish-prep wrote
  run.log         the project's run log, if it has one
  manifest.json   what this act is, and what every input and output hashed to

What the manifest records, and why the inputs matter as much as the outputs:

  inputs   every file the render depends on, with its sha256: the specs, the
           narration audio, the rendered clips, the channel config, any data
           files the run read. A manifest with only the output hash tells you
           the render changed; it does not tell you what changed it.
  outputs  every file the run produced that is not copied, with sha256, bytes
           and, for media, duration, resolution, frame rate and codec.
  commands the command sequence the project's own state says it ran, in order.

Usage
  collect_act.py PROJECT --into acts/<slug> [--data FILE ...] [--json]
  collect_act.py --verify acts/<slug>

`--verify` recomputes the hashes of the collected files against the manifest, so
a fresh clone can tell a complete act from a truncated one. Exit 1 on any
mismatch, on a missing output, or on a file the manifest does not list.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 1
TEXT_SUFFIXES = {".json", ".md", ".txt", ".csv", ".srt", ".vtt", ".yaml", ".yml"}
MEDIA_SUFFIXES = {".mp4", ".mov", ".wav", ".mp3", ".m4a", ".mkv", ".webm"}

# The stages a project records, in the order the CLI runs them.
STAGE_ORDER = ["research", "verify", "story", "storyboard", "place", "scenes",
               "narrate", "render", "assemble", "qa", "publish-prep"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def file_record(path: Path, root: Path, role: str) -> dict:
    rec = {"path": path.relative_to(root).as_posix(), "role": role,
           "bytes": path.stat().st_size, "sha256": sha256(path)}
    if path.suffix.lower() in MEDIA_SUFFIXES:
        rec.update(probe(path))
    return rec


def probe(path: Path) -> dict:
    """Duration, resolution, frame rate and codec, from ffprobe when it is here."""
    exe = shutil.which("ffprobe")
    if not exe:
        return {"probe": "ffprobe not available"}
    try:
        out = subprocess.run(
            [exe, "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height,r_frame_rate,codec_name:format=duration",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=60, check=True).stdout
        data = json.loads(out or "{}")
    except (subprocess.SubprocessError, json.JSONDecodeError, OSError) as exc:
        return {"probe": f"ffprobe failed: {exc}"}
    stream = (data.get("streams") or [{}])[0]
    rate = stream.get("r_frame_rate", "")
    fps = None
    if "/" in rate:
        num, den = rate.split("/", 1)
        try:
            fps = round(float(num) / float(den), 3) if float(den) else None
        except ValueError:
            fps = None
    duration = data.get("format", {}).get("duration")
    return {"duration_s": round(float(duration), 3) if duration else None,
            "width": stream.get("width"), "height": stream.get("height"),
            "fps": fps, "codec": stream.get("codec_name")}


def tool_version(command: list[str]) -> str:
    exe = shutil.which(command[0])
    if not exe:
        return "not available"
    try:
        out = subprocess.run([exe] + command[1:], capture_output=True, text=True,
                             timeout=30).stdout.strip().splitlines()
        return out[0] if out else "no output"
    except (subprocess.SubprocessError, OSError):
        return "not available"


def framework_record(repo_root: Path) -> dict:
    commit = "unknown"
    try:
        commit = subprocess.run(["git", "-C", str(repo_root), "rev-parse", "HEAD"],
                                capture_output=True, text=True, timeout=30).stdout.strip() or "unknown"
        dirty = subprocess.run(["git", "-C", str(repo_root), "status", "--porcelain"],
                               capture_output=True, text=True, timeout=30).stdout.strip()
        if dirty:
            commit += "+dirty"
    except (subprocess.SubprocessError, OSError):
        pass
    return {"commit": commit,
            "python": platform.python_version(),
            "ffmpeg": tool_version(["ffmpeg", "-version"]),
            "chrome": tool_version(["google-chrome", "--version"]),
            "platform": platform.platform()}


def reproduce_commands(project: Path, state: dict) -> list[str]:
    """The command sequence the project's own state says it ran, in order."""
    done = set(state.get("completed_stages", []))
    slug = Path(project).name
    commands = [f"r2v init {slug} --title \"{state.get('title', '')}\""]
    for stage in STAGE_ORDER:
        if stage in done:
            commands.append(f"r2v --project {slug} {stage}")
    return commands


def collect(project: Path, into: Path, data_files: list[Path], repo_root: Path) -> tuple[dict, list[str]]:
    problems: list[str] = []
    state_path = project / ".r2v" / "project.json"
    if not state_path.exists():
        raise SystemExit(f"{project}: no .r2v/project.json, so this is not an r2v project")
    state = json.loads(state_path.read_text(encoding="utf-8"))

    if into.exists():
        shutil.rmtree(into)
    (into / "spec").mkdir(parents=True)

    inputs: list[dict] = []
    copied: list[dict] = []

    artifacts = project / "artifacts"
    if not artifacts.is_dir():
        problems.append("no artifacts/ directory: the act has no spec to reproduce from")
    else:
        for path in sorted(artifacts.iterdir()):
            if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
                inputs.append(file_record(path, project, "spec"))
                shutil.copy2(path, into / "spec" / path.name)
                copied.append(file_record(into / "spec" / path.name, into, "spec"))

    publish = project / "media" / "publish"
    if publish.is_dir():
        for path in sorted(publish.rglob("*")):
            if path.is_file() and path.suffix.lower() in TEXT_SUFFIXES:
                target = into / "text" / path.relative_to(publish)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
                copied.append(file_record(target, into, "text"))

    log = project / ".r2v" / "logs" / "run.log"
    if log.exists():
        shutil.copy2(log, into / "run.log")
        copied.append(file_record(into / "run.log", into, "log"))

    for extra in data_files:
        if extra.exists():
            inputs.append(file_record(extra, project if project in extra.parents else extra.parent,
                                      "data"))
        else:
            problems.append(f"declared data file {extra} does not exist")

    channel = project / ".r2v" / "channel.json"
    if channel.exists():
        inputs.append(file_record(channel, project, "channel"))

    for folder, role in ((project / "media" / "narration", "audio"),
                         (project / "media" / "clips", "clip")):
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                if path.is_file():
                    inputs.append(file_record(path, project, role))

    outputs: list[dict] = []
    master = project / "media" / "master" / "master.mp4"
    if master.exists():
        outputs.append(file_record(master, project, "master"))
    else:
        problems.append("no media/master/master.mp4: the act has no render to reproduce, "
                        "so collecting it now would record an act that never finished")
    for path in sorted((project / "media").glob("*/*")):
        if path.is_file() and path.suffix.lower() in MEDIA_SUFFIXES and "master" not in path.parts:
            outputs.append(file_record(path, project, "media"))

    manifest = {
        "schema": SCHEMA,
        "act": {"slug": into.name, "title": state.get("title", ""),
                "project_id": state.get("id", ""), "channel": state.get("channel", ""),
                "created_at": state.get("created_at", ""),
                "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        "framework": framework_record(repo_root),
        "reproduce": {"commands": reproduce_commands(project, state),
                      "recorded_from": "project.json completed_stages"},
        "inputs": inputs,
        "outputs": outputs,
        "files": copied,
    }
    (into / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n",
                                        encoding="utf-8")
    return manifest, problems


def verify(act: Path) -> int:
    manifest_path = act / "manifest.json"
    if not manifest_path.exists():
        print(f"{act}: no manifest.json")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    problems = []
    for rec in manifest.get("files", []):
        path = act / rec["path"]
        if not path.exists():
            problems.append(f"{rec['path']}: listed in the manifest, missing from the act")
        elif sha256(path) != rec["sha256"]:
            problems.append(f"{rec['path']}: hash differs from the manifest")
    listed = {rec["path"] for rec in manifest.get("files", [])} | {"manifest.json"}
    for path in sorted(act.rglob("*")):
        if path.is_file():
            rel = path.relative_to(act).as_posix()
            if rel not in listed:
                problems.append(f"{rel}: in the act but not in the manifest")
    print(f"{len(manifest.get('files', []))} file(s) checked against the manifest")
    for p in problems:
        print(f"FAIL {p}")
    print("act intact" if not problems else f"{len(problems)} problem(s)")
    return 1 if problems else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project", nargs="?", help="the r2v project directory")
    ap.add_argument("--into", help="the act directory to write, e.g. acts/2026-12-31-even-odds")
    ap.add_argument("--data", action="append", default=[], help="a data file the run read")
    ap.add_argument("--verify", metavar="ACT", help="check an act against its manifest")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.verify:
        return verify(Path(args.verify))
    if not args.project or not args.into:
        ap.error("give PROJECT and --into, or --verify ACT")

    repo_root = Path(__file__).resolve().parent.parent
    manifest, problems = collect(Path(args.project).resolve(), Path(args.into).resolve(),
                                 [Path(p).resolve() for p in args.data], repo_root)
    if args.json:
        print(json.dumps({"manifest": manifest, "problems": problems}, indent=1))
    else:
        print(f"act {manifest['act']['slug']}: {len(manifest['files'])} file(s) copied, "
              f"{len(manifest['inputs'])} input(s) hashed, {len(manifest['outputs'])} output(s) hashed")
        for p in problems:
            print(f"FAIL {p}")
        print("collected" if not problems else f"{len(problems)} problem(s); the act is incomplete")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
