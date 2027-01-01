"""Phase-5 agentic per-segment manim codegen and clip render."""

from __future__ import annotations

import re
import shutil
import subprocess
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from loguru import logger

from paper2video.contracts.io import (
    SCRIPT_RECORD_TYPES,
    read_jsonl,
    validate_artifact,
    write_jsonl,
)

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "but",
    "by",
    "for",
    "from",
    "in",
    "into",
    "is",
    "it",
    "its",
    "of",
    "on",
    "or",
    "so",
    "than",
    "that",
    "the",
    "their",
    "then",
    "these",
    "this",
    "to",
    "until",
    "we",
    "with",
}
BRIEF_BY_TEMPLATE = {
    "title-hook": "Expectation mismatch",
    "concept-intro": "Concept map and setup",
    "problem-contrast": "Memorization vs generalization",
    "definition-card": "Core object and notation",
    "worked-example": "Stepwise transformation",
    "mechanism-flow": "Optimization phase transition",
    "equation-build": "Rule as symbolic form",
    "results-plot": "Late-rise validation curve",
    "limitations-callout": "Scope boundary and caveat",
    "recap-summary": "Three takeaway structure",
    "transition-bridge": "Bridge to next idea",
    "synthesis-board": "Connections across sections",
}


@dataclass(frozen=True)
class RenderShot:
    order_index: int
    scene_id: str
    segment_id: str
    chapter_id: str
    visual_template: str
    visual_intent: str
    run_time_sec: float
    narration_text: str
    key_terms: list[str]
    visual_brief: str
    scene_actions: list[str]


@dataclass(frozen=True)
class SegmentSceneResult:
    order_index: int
    segment_id: str
    scene_class: str
    source_path: Path
    clip_path: Path | None
    error: str | None = None


@dataclass(frozen=True)
class Phase5Result:
    generated_scene: Path
    codegen_manifest: Path
    rendered_video: Path | None
    failed_segments: list[str]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _extract_key_terms(text: str, *, max_terms: int = 4) -> list[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9_-]*", text.lower())
    out: list[str] = []
    seen: set[str] = set()
    for token in tokens:
        if token in STOPWORDS or len(token) < 4 or token in seen:
            continue
        seen.add(token)
        out.append(token)
        if len(out) >= max_terms:
            break
    return out


def _build_visual_brief(
    *,
    visual_template: str,
    visual_intent: str,
    narration_text: str,
    key_terms: list[str],
) -> str:
    base = BRIEF_BY_TEMPLATE.get(visual_template, "Visual explanation")
    if key_terms:
        return f"{base}: {', '.join(key_terms[:2])}"
    if visual_intent:
        return f"{base} ({visual_intent})"
    excerpt = narration_text.strip().split(".")[0].strip()
    return excerpt if excerpt else base


def _script_segment_map(script_rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for idx, row in enumerate(script_rows, start=1):
        if row.get("record_type") not in SCRIPT_RECORD_TYPES:
            continue
        segment_id = row.get("segment_id")
        narration_text = row.get("narration_text")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"script row {idx}: segment_id must be non-empty")
        if not isinstance(narration_text, str) or not narration_text.strip():
            raise ValueError(f"script row {idx}: narration_text must be non-empty")
        out[segment_id] = {
            "segment_id": segment_id,
            "chapter_id": row.get("chapter_id", ""),
            "order_index": row.get("order_index", 0),
            "narration_text": narration_text.strip(),
        }
    if not out:
        raise ValueError("No narration rows found in video script")
    return out


def _spec_actions_map(spec_rows: list[dict[str, Any]]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for idx, row in enumerate(spec_rows, start=1):
        if row.get("record_type") != "animation_spec":
            continue
        segment_id = row.get("segment_id")
        scene_actions = row.get("scene_actions")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"animation_spec row {idx}: segment_id missing")
        if not isinstance(scene_actions, list):
            scene_actions = []
        out[segment_id] = [str(item) for item in scene_actions if str(item).strip()]
    if not out:
        raise ValueError("No animation_spec rows found")
    return out


def _build_render_shots(
    *,
    scene_rows: list[dict[str, Any]],
    script_rows: list[dict[str, Any]],
    spec_rows: list[dict[str, Any]],
) -> list[RenderShot]:
    script_map = _script_segment_map(script_rows)
    actions_map = _spec_actions_map(spec_rows)
    shots: list[RenderShot] = []

    for idx, row in enumerate(scene_rows, start=1):
        if row.get("record_type") != "scene_timing":
            continue
        segment_id = row.get("segment_id")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"scene row {idx}: segment_id missing")
        if segment_id not in script_map:
            raise ValueError(f"scene row {idx}: segment_id {segment_id!r} missing script")

        order_index = row.get("order_index")
        run_time_sec = row.get("run_time_sec")
        visual_template = row.get("visual_template")
        if not isinstance(order_index, int):
            raise ValueError(f"scene row {idx}: order_index must be int")
        if not isinstance(run_time_sec, int | float) or float(run_time_sec) <= 0:
            raise ValueError(f"scene row {idx}: run_time_sec must be > 0")
        if not isinstance(visual_template, str) or not visual_template:
            raise ValueError(f"scene row {idx}: visual_template must be non-empty")

        script_seg = script_map[segment_id]
        key_terms = _extract_key_terms(script_seg["narration_text"])
        visual_brief = _build_visual_brief(
            visual_template=visual_template,
            visual_intent=str(row.get("visual_intent", "")),
            narration_text=script_seg["narration_text"],
            key_terms=key_terms,
        )
        shots.append(
            RenderShot(
                order_index=order_index,
                scene_id=str(row.get("scene_id", f"scene-{segment_id}")),
                segment_id=segment_id,
                chapter_id=str(
                    row.get("chapter_id") or script_seg.get("chapter_id") or "chapter-unknown"
                ),
                visual_template=visual_template,
                visual_intent=str(row.get("visual_intent", "")),
                run_time_sec=float(run_time_sec),
                narration_text=script_seg["narration_text"],
                key_terms=key_terms,
                visual_brief=visual_brief,
                scene_actions=actions_map.get(segment_id, []),
            )
        )
    shots.sort(key=lambda item: item.order_index)
    if not shots:
        raise ValueError("No scene_timing rows found")
    return shots


def _short(text: str, *, limit: int = 120) -> str:
    compact = " ".join(text.strip().split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"


def _compact_scene_actions(actions: list[str], *, max_items: int = 3) -> list[str]:
    return [_short(action, limit=180) for action in actions[:max_items]]


def _safe_segment_token(value: str) -> str:
    token = re.sub(r"[^A-Za-z0-9_]+", "_", value)
    token = token.strip("_")
    return token or "segment"


# ---------------------------------------------------------------------------
# Agent prompt — tells agent to write, render, and iterate
# ---------------------------------------------------------------------------


def _agent_prompt(
    *,
    shot: RenderShot,
    previous_shot: RenderShot | None,
    next_shot: RenderShot | None,
    source_path: Path,
    clip_path: Path | None,
    manim_dir: Path,
) -> str:
    narration_summary = _short(shot.narration_text, limit=260)
    actions = _compact_scene_actions(shot.scene_actions)
    class_name = f"Seg{shot.order_index}_{_safe_segment_token(shot.segment_id)}"
    source_abs = source_path.resolve()
    manim_abs = manim_dir.resolve()
    venv_manimgl = manim_abs / ".venv" / "bin" / "manimgl"
    render_cmd = f"cd {manim_abs} && {venv_manimgl} {source_abs} {class_name} -w"
    expected_mp4 = manim_abs / "videos" / f"{class_name}.mp4"

    render_block = ""
    if clip_path is not None:
        clip_abs = clip_path.resolve()
        render_block = (
            f"\n## Render\n"
            f"After writing the scene file, render it:\n"
            f"```\n{render_cmd}\n```\n"
            f"The .mp4 will appear at: {expected_mp4}\n"
            f"Then copy it: cp {expected_mp4} {clip_abs}\n"
            f"If manimgl fails, read the error output, fix the code, and retry.\n"
            f"Keep iterating until the .mp4 file exists.\n"
        )

    return (
        f"# Task: Generate and render manimlib animation for segment {shot.segment_id}\n\n"
        f"Write the scene file to: {source_abs}\n"
        f"Define exactly one class named `{class_name}(Scene)`.\n"
        f"{render_block}\n"
        f"## Hard constraints\n"
        f"- `from manimlib import *` at the top.\n"
        f"- Implement `construct(self)` with the full animation.\n"
        f"- Total animation duration must be ~{shot.run_time_sec:.1f}s (within +/- 0.15s).\n"
        f"- Use visual animations (geometric, diagrammatic, transforms) — not subtitle text.\n"
        f"- No external assets, no file I/O, no network calls, no interactive handlers.\n\n"
        f"## Segment context\n"
        f"- order_index: {shot.order_index}\n"
        f"- chapter_id: {shot.chapter_id}\n"
        f"- segment_id: {shot.segment_id}\n"
        f"- visual_template: {shot.visual_template}\n"
        f"- visual_intent: {shot.visual_intent}\n"
        f"- visual_brief: {shot.visual_brief}\n"
        f"- key_terms: {shot.key_terms}\n"
        f"- narration_summary: {narration_summary}\n"
        f"- action_hints: {actions}\n"
        f"- previous_segment: {previous_shot.segment_id if previous_shot else 'None'}\n"
        f"- next_segment: {next_shot.segment_id if next_shot else 'None'}\n"
    )


def _with_skill_path(prompt: str, skill_path: Path | None) -> str:
    if skill_path is None:
        return prompt
    return f"{prompt.rstrip()}\n\nRead and apply this skill file before starting: {skill_path}\n"


# ---------------------------------------------------------------------------
# Agent invocation
# ---------------------------------------------------------------------------


def _run_agent(*, prompt: str, agent_cli: str, agent_model: str | None) -> str:
    cli_name = Path(agent_cli).name.lower()
    if "claude" in cli_name:
        argv = [
            agent_cli,
            "-p",
            prompt,
            "--allowedTools",
            "Bash,Read,Write,Edit,Glob,Grep",
        ]
        if agent_model:
            argv.extend(["--model", agent_model])
    else:
        argv = [agent_cli, "exec", "--skip-git-repo-check", prompt]
        if agent_model:
            argv.extend(["--model", agent_model])

    proc = subprocess.run(
        argv,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Agent invocation failed ({proc.returncode}). stderr={proc.stderr[:500]}"
        )
    return proc.stdout.strip() or proc.stderr.strip()


def _scene_class_name(source: str) -> str:
    match = re.search(r"class\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*Scene\s*\)", source)
    if not match:
        raise ValueError("Could not find Scene class name in generated code")
    return match.group(1)


# ---------------------------------------------------------------------------
# Concat
# ---------------------------------------------------------------------------


def _write_concat_manifest(path: Path, clips: list[Path]) -> None:
    lines = []
    for clip in clips:
        resolved = clip.resolve()
        escaped = str(resolved).replace("'", "'\\''")
        lines.append(f"file '{escaped}'")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _concat_clips(
    *,
    clips: list[Path],
    out_video: Path,
    ffmpeg_bin: str,
) -> None:
    if not clips:
        raise ValueError("No segment clips to concatenate")
    concat_manifest = out_video.parent / "segment_clips.concat.txt"
    _write_concat_manifest(concat_manifest, clips)
    command = [
        ffmpeg_bin,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_manifest),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-an",
        str(out_video),
    ]
    proc = subprocess.run(command, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"Clip concat failed: {proc.stderr.strip()}")


# ---------------------------------------------------------------------------
# Per-segment codegen + render (agent does both)
# ---------------------------------------------------------------------------


def _single_segment_codegen_render(
    *,
    shot: RenderShot,
    previous_shot: RenderShot | None,
    next_shot: RenderShot | None,
    run_dir: Path,
    render: bool,
    manim_dir: Path,
    agent_cli: str,
    agent_model: str | None,
    skill_path: Path | None,
) -> SegmentSceneResult:
    token = _safe_segment_token(shot.segment_id)
    class_name = f"Seg{shot.order_index}_{token}"
    source_path = run_dir / "segment_scenes" / f"{shot.order_index:04d}_{token}.py"
    source_path.parent.mkdir(parents=True, exist_ok=True)

    clip_path: Path | None = None
    if render:
        clip_path = run_dir / "segment_clips" / f"{shot.order_index:04d}_{token}.mp4"
        clip_path.parent.mkdir(parents=True, exist_ok=True)

    prompt = _agent_prompt(
        shot=shot,
        previous_shot=previous_shot,
        next_shot=next_shot,
        source_path=source_path,
        clip_path=clip_path,
        manim_dir=manim_dir,
    )
    prompt = _with_skill_path(prompt, skill_path)

    logger.info(f"[phase5] Starting agent for {shot.segment_id} ({shot.run_time_sec:.1f}s)")
    _run_agent(prompt=prompt, agent_cli=agent_cli, agent_model=agent_model)

    # Verify the agent produced the source file
    if not source_path.exists():
        raise ValueError(f"Agent did not write source file: {source_path}")

    # Read class name from whatever the agent wrote
    source_text = source_path.read_text(encoding="utf-8")
    try:
        scene_class = _scene_class_name(source_text)
    except ValueError:
        scene_class = class_name

    # Verify clip if render was requested
    if render and clip_path is not None:
        expected_mp4 = manim_dir.resolve() / "videos" / f"{scene_class}.mp4"
        # Agent may have rendered but not copied — try to recover
        if not clip_path.exists() and expected_mp4.exists():
            clip_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(expected_mp4, clip_path)
        if not clip_path.exists():
            raise ValueError(
                f"Agent did not produce clip for {shot.segment_id}. "
                f"Checked: {clip_path} and {expected_mp4}"
            )

    logger.info(f"[phase5] Completed {shot.segment_id} -> {clip_path or source_path}")
    return SegmentSceneResult(
        order_index=shot.order_index,
        segment_id=shot.segment_id,
        scene_class=scene_class,
        source_path=source_path,
        clip_path=clip_path,
    )


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def run_phase5_template_render(
    *,
    scene_timeline_path: Path,
    video_script_path: Path,
    animation_spec_path: Path,
    run_dir: Path,
    scene_class: str = "TemplateTimeline",
    out_scene_name: str = "generated_template_timeline.py",
    render: bool = True,
    manim_dir: Path = Path("manim"),
    out_video_name: str = "template_timeline.mp4",
    agent_cli: str = "codex",
    agent_model: str | None = None,
    skill_path: Path | None = None,
    max_workers: int = 4,
    ffmpeg_bin: str = "ffmpeg",
) -> Phase5Result:
    del scene_class
    if max_workers <= 0:
        raise ValueError("max_workers must be > 0")
    if not scene_timeline_path.exists():
        raise ValueError(f"Scene timeline not found: {scene_timeline_path}")
    if not video_script_path.exists():
        raise ValueError(f"Video script not found: {video_script_path}")
    if not animation_spec_path.exists():
        raise ValueError(f"Animation spec not found: {animation_spec_path}")
    if skill_path is not None and not skill_path.exists():
        raise ValueError(f"Skill path not found: {skill_path}")

    validate_artifact(scene_timeline_path, artifact_type="scene_timeline")
    validate_artifact(video_script_path, artifact_type="video_script")
    validate_artifact(animation_spec_path, artifact_type="animation_spec")

    scene_rows = read_jsonl(scene_timeline_path)
    script_rows = read_jsonl(video_script_path)
    spec_rows = read_jsonl(animation_spec_path)
    shots = _build_render_shots(
        scene_rows=scene_rows,
        script_rows=script_rows,
        spec_rows=spec_rows,
    )

    run_dir.mkdir(parents=True, exist_ok=True)
    by_segment: dict[str, SegmentSceneResult] = {}
    failed_segments: list[str] = []
    to_render: list[tuple[int, RenderShot]] = []

    # Resume: collect already-done segments, queue the rest
    for idx, shot in enumerate(shots):
        token = _safe_segment_token(shot.segment_id)
        clip_candidate = run_dir / "segment_clips" / f"{shot.order_index:04d}_{token}.mp4"
        source_candidate = run_dir / "segment_scenes" / f"{shot.order_index:04d}_{token}.py"
        if render and clip_candidate.exists() and source_candidate.exists():
            source_text = source_candidate.read_text(encoding="utf-8")
            try:
                sc = _scene_class_name(source_text)
            except ValueError:
                sc = f"Seg{shot.order_index}_{token}"
            logger.info(f"[phase5] Skipping {shot.segment_id} (clip exists)")
            by_segment[shot.segment_id] = SegmentSceneResult(
                order_index=shot.order_index,
                segment_id=shot.segment_id,
                scene_class=sc,
                source_path=source_candidate,
                clip_path=clip_candidate,
            )
        else:
            to_render.append((idx, shot))

    logger.info(
        f"[phase5] {len(by_segment)} cached, {len(to_render)} to render (max_workers={max_workers})"
    )

    # Parallel codegen + render
    futures: dict[Future[SegmentSceneResult], RenderShot] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for idx, shot in to_render:
            previous_shot = shots[idx - 1] if idx > 0 else None
            next_shot = shots[idx + 1] if idx + 1 < len(shots) else None
            future = executor.submit(
                _single_segment_codegen_render,
                shot=shot,
                previous_shot=previous_shot,
                next_shot=next_shot,
                run_dir=run_dir,
                render=render,
                manim_dir=manim_dir,
                agent_cli=agent_cli,
                agent_model=agent_model,
                skill_path=skill_path,
            )
            futures[future] = shot

        for future in as_completed(futures):
            shot = futures[future]
            token = _safe_segment_token(shot.segment_id)
            try:
                by_segment[shot.segment_id] = future.result()
            except Exception as exc:
                logger.error(f"[phase5] FAILED {shot.segment_id}: {exc}")
                failed_segments.append(shot.segment_id)
                by_segment[shot.segment_id] = SegmentSceneResult(
                    order_index=shot.order_index,
                    segment_id=shot.segment_id,
                    scene_class=f"Seg{shot.order_index}_{token}",
                    source_path=run_dir / "segment_scenes" / f"{shot.order_index:04d}_{token}.py",
                    clip_path=None,
                    error=str(exc),
                )

    results = [by_segment[shot.segment_id] for shot in shots]

    # Write codegen manifest
    codegen_manifest_path = run_dir / "segment_scene_codegen.jsonl"
    write_jsonl(
        codegen_manifest_path,
        [
            {
                "record_type": "segment_scene_codegen",
                "order_index": item.order_index,
                "segment_id": item.segment_id,
                "scene_class": item.scene_class,
                "source_path": str(item.source_path),
                "clip_path": str(item.clip_path) if item.clip_path else None,
                "error": item.error,
            }
            for item in sorted(results, key=lambda item: item.order_index)
        ],
    )

    # Write scene index
    scene_index_path = run_dir / out_scene_name
    lines = [
        "# Auto-generated segment scene index",
        "SEGMENT_SCENE_FILES = [",
    ]
    for item in sorted(results, key=lambda item: item.order_index):
        lines.append(f"    {str(item.source_path)!r},")
    lines.append("]")
    scene_index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Concat successful clips
    rendered_video: Path | None = None
    if render:
        if not manim_dir.exists():
            raise ValueError(f"manim dir not found: {manim_dir}")
        clips = [
            item.clip_path
            for item in sorted(results, key=lambda item: item.order_index)
            if item.clip_path is not None
        ]
        if clips:
            rendered_video = run_dir / out_video_name
            _concat_clips(clips=clips, out_video=rendered_video, ffmpeg_bin=ffmpeg_bin)
            logger.info(f"[phase5] Concatenated {len(clips)}/{len(shots)} clips")
        else:
            logger.warning("[phase5] No clips produced — skipping concat")

    if failed_segments:
        logger.warning(
            f"[phase5] {len(failed_segments)}/{len(shots)} segments failed: "
            f"{', '.join(failed_segments)}"
        )

    return Phase5Result(
        generated_scene=scene_index_path,
        codegen_manifest=codegen_manifest_path,
        rendered_video=rendered_video,
        failed_segments=failed_segments,
    )
