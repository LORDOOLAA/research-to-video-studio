"""The publishing kit: everything a person needs to upload, and nothing automatic.

Upload is deliberately out of scope for v0.1. A YouTube upload needs an OAuth
consent flow against somebody's own channel, and a framework that ships a button
for it invites exactly the accident the user of this project asked to be protected
from. So this module produces a folder, validates the metadata against the
platform's rules, and stops.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from ...core.util import now_iso


def build_kit(*, title: str, script: dict, timeline: list[dict], narration: dict,
              ledger: dict, config, out_dir: str | Path, master: str | None,
              subtitles: str | None, source: dict | None = None) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = {scene["id"]: scene for scene in script.get("scenes", [])}

    chapters = []
    for entry in timeline:
        if entry["start_s"] <= 0.01 and chapters:
            continue
        chapters.append({"start_s": round(entry["start_s"], 2),
                         "title": _chapter_title(scenes.get(entry["scene_id"], {}))})
    if chapters:
        chapters[0]["start_s"] = 0.0

    description_lines = [title, ""]
    if source:
        description_lines.append(
            f"Source: {source.get('title', '')} {source.get('url', '')}".strip()
        )
        if source.get("publication_status"):
            description_lines.append(f"Publication status: {source['publication_status']}")
        description_lines.append("")
    description_lines.append("Chapters:")
    for chapter in chapters:
        description_lines.append(f"{_clock(chapter['start_s'])} {chapter['title']}")
    description_lines.append("")
    description_lines.append(
        f"Claims in this episode trace to a ledger of {len(ledger.get('claims', []))} entries."
    )
    description = "\n".join(description_lines)

    tags = _tags(title, script)

    files: list[str] = []
    if master and Path(master).exists():
        target = out_dir / "master.mp4"
        shutil.copy2(master, target)
        files.append(target.name)
    if subtitles and Path(subtitles).exists():
        target = out_dir / "captions.srt"
        shutil.copy2(subtitles, target)
        files.append(target.name)

    credits = out_dir / "CREDITS.md"
    credits.write_text(_credits(title, source), encoding="utf-8")
    files.append(credits.name)

    artifact = {
        "title": title,
        "title_options": [title],
        "description": description,
        "chapters": chapters,
        "tags": tags,
        "thumbnail": None,
        "credits": _credits(title, source),
        "source": source or {},
        "target": str(config.get("publish.target", "dry_run")),
        "dry_run": str(config.get("publish.target", "dry_run")) == "dry_run",
        "files": files,
    }
    problems = validate_metadata(artifact, config)
    artifact["validation"] = {"problems": problems, "checked_at": now_iso()}
    return artifact


def validate_metadata(artifact: dict, config) -> list[str]:
    problems: list[str] = []
    max_title = int(config.get("publish.max_title_chars", 100))
    max_description = int(config.get("publish.max_description_chars", 5000))
    min_chapters = int(config.get("publish.min_chapters", 3))
    min_chapter_s = float(config.get("publish.min_chapter_s", 10))

    if not artifact.get("title"):
        problems.append("no title")
    elif len(artifact["title"]) > max_title:
        problems.append(f"title is {len(artifact['title'])} characters, over {max_title}")
    if len(artifact.get("description", "")) > max_description:
        problems.append(f"description is {len(artifact['description'])} characters, over {max_description}")

    chapters = artifact.get("chapters") or []
    if len(chapters) < min_chapters:
        problems.append(f"{len(chapters)} chapters; the platform needs at least {min_chapters}")
    else:
        if abs(float(chapters[0]["start_s"])) > 0.5:
            problems.append("the first chapter must start at 0:00")
        for index in range(1, len(chapters)):
            gap = float(chapters[index]["start_s"]) - float(chapters[index - 1]["start_s"])
            if gap < min_chapter_s:
                problems.append(
                    f"chapter {index + 1} starts {gap:.0f}s after the previous one; "
                    f"the platform needs at least {min_chapter_s:.0f}s"
                )
    if not artifact.get("tags"):
        problems.append("no tags")
    return problems


def _chapter_title(scene: dict) -> str:
    idea = (scene.get("idea") or "").strip()
    if not idea:
        return scene.get("id", "Scene")
    return idea[0].upper() + idea[1:] if len(idea) <= 80 else idea[:77].rstrip() + "…"


def _clock(seconds: float) -> str:
    total = int(seconds)
    return f"{total // 60}:{total % 60:02d}"


def _tags(title: str, script: dict) -> list[str]:
    words = {word.strip(".,:;!?()").lower() for word in title.split()}
    words |= {word.strip(".,:;!?()").lower() for word in (script.get("thesis") or "").split()}
    return sorted({word for word in words if len(word) > 3})[:15]


def _credits(title: str, source: dict | None) -> str:
    lines = [f"# Credits — {title}", ""]
    if source:
        lines.append(f"Source: {source.get('title', '')} {source.get('url', '')}".strip())
        if source.get("licence"):
            lines.append(f"Source licence: {source['licence']}")
    lines += ["", "Made with research-to-video-studio (MIT).", ""]
    return "\n".join(lines)
