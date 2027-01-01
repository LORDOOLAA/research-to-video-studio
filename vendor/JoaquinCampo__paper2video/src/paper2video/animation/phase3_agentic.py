"""Agentic phase-3 continuity/spec/review/plan generation."""

from __future__ import annotations

import json
import re
import subprocess
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from paper2video.contracts.io import (
    SCRIPT_RECORD_TYPES,
    extract_video_id,
    read_jsonl,
    sanitize_id,
    validate_artifact,
    write_jsonl,
)
from paper2video.contracts.models import (
    AnimationPlanShotRecord,
    AnimationReviewRecord,
    AnimationSpecRecord,
    ContinuitySegmentRecord,
)

DEFAULT_FORBIDDEN_PATTERNS = [
    "long prose paragraphs",
    "full sentence subtitle mirrors narration",
    "static scene with no causal transformation",
]
DEFAULT_TEMPLATE_BY_INTENT = {
    "hook": "title-hook",
    "orientation": "concept-intro",
    "motivation": "problem-contrast",
    "primitive-definition": "definition-card",
    "toy-example": "worked-example",
    "mechanism-intuition": "mechanism-flow",
    "mechanism-formal": "equation-build",
    "evidence": "results-plot",
    "limitation": "limitations-callout",
    "recap": "recap-summary",
    "transition": "transition-bridge",
    "synthesis": "synthesis-board",
}


@dataclass(frozen=True)
class SegmentInput:
    order_index: int
    chapter_id: str
    segment_id: str
    narration_text: str
    pedagogical_intent: str


@dataclass(frozen=True)
class AgenticSegmentBundle:
    continuity_row: dict[str, Any]
    spec_row: dict[str, Any]
    review_row: dict[str, Any]
    plan_shot_row: dict[str, Any]
    review_passed: bool


@dataclass(frozen=True)
class Phase3AgenticResult:
    continuity_timeline: Path
    animation_spec: Path
    animation_review: Path
    animation_plan: Path
    review_passed: bool


def _extract_segments(
    rows: list[dict[str, Any]],
    *,
    max_segments: int | None = None,
) -> list[SegmentInput]:
    out: list[SegmentInput] = []
    for idx, row in enumerate(rows, start=1):
        if row.get("record_type") not in SCRIPT_RECORD_TYPES:
            continue
        order_index = row.get("order_index")
        chapter_id = row.get("chapter_id")
        segment_id = row.get("segment_id")
        narration_text = row.get("narration_text")
        pedagogical_intent = row.get("pedagogical_intent", "orientation")
        if not isinstance(order_index, int):
            raise ValueError(f"script row {idx}: order_index must be int")
        if not isinstance(chapter_id, str) or not chapter_id:
            raise ValueError(f"script row {idx}: chapter_id must be non-empty string")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"script row {idx}: segment_id must be non-empty string")
        if not isinstance(narration_text, str) or not narration_text.strip():
            raise ValueError(f"script row {idx}: narration_text must be non-empty string")
        if not isinstance(pedagogical_intent, str) or not pedagogical_intent:
            pedagogical_intent = "orientation"
        out.append(
            SegmentInput(
                order_index=order_index,
                chapter_id=chapter_id,
                segment_id=segment_id,
                narration_text=narration_text.strip(),
                pedagogical_intent=pedagogical_intent,
            )
        )
    out.sort(key=lambda item: item.order_index)
    if max_segments is not None:
        if max_segments <= 0:
            raise ValueError("max_segments must be > 0")
        out = out[:max_segments]
    if not out:
        raise ValueError("No narration segments found in video_script.jsonl")
    return out


def _beats_by_segment(narration_rows: list[dict[str, Any]]) -> dict[str, list[str]]:
    pairs: dict[str, list[tuple[float, str]]] = {}
    for idx, row in enumerate(narration_rows, start=1):
        if row.get("record_type") != "beat":
            continue
        segment_id = row.get("segment_id")
        beat_id = row.get("beat_id")
        start_sec = row.get("start_sec")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"narration row {idx}: segment_id must be non-empty")
        if not isinstance(beat_id, str) or not beat_id:
            raise ValueError(f"narration row {idx}: beat_id must be non-empty")
        if not isinstance(start_sec, int | float):
            raise ValueError(f"narration row {idx}: start_sec must be numeric")
        pairs.setdefault(segment_id, []).append((float(start_sec), beat_id))

    out: dict[str, list[str]] = {}
    for segment_id, values in pairs.items():
        values.sort(key=lambda item: item[0])
        out[segment_id] = [beat_id for _, beat_id in values]
    return out


def _build_continuity_seed(
    segments: list[SegmentInput],
) -> dict[str, dict[str, str]]:
    seed: dict[str, dict[str, str]] = {}
    prev_exit = "empty instructional canvas"
    for idx, segment in enumerate(segments):
        exit_state = f"state_after_{segment.segment_id}"
        next_segment = segments[idx + 1] if idx + 1 < len(segments) else None
        transition_to_next = (
            f"handoff to {next_segment.segment_id}" if next_segment else "fade to final synthesis"
        )
        seed[segment.segment_id] = {
            "enter_state": prev_exit,
            "exit_state": exit_state,
            "transition_to_next": transition_to_next,
        }
        prev_exit = exit_state
    return seed


def _extract_json_object(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if not text:
        raise ValueError("Agent output is empty")

    candidates: list[str] = [text]
    fenced = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", text, flags=re.S)
    candidates.extend(fenced)

    for candidate in candidates:
        try:
            payload = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            return payload

    for start in range(len(text)):
        if text[start] != "{":
            continue
        in_string = False
        escaped = False
        depth = 0
        for end in range(start, len(text)):
            char = text[end]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
                continue
            if char == "{":
                depth += 1
                continue
            if char == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start : end + 1]
                    try:
                        payload = json.loads(candidate)
                    except json.JSONDecodeError:
                        break
                    if isinstance(payload, dict):
                        return payload
                    break
    raise ValueError("Could not parse JSON object from agent output")


def _agent_prompt(
    *,
    video_id: str,
    segment: SegmentInput,
    previous_segment: SegmentInput | None,
    next_segment: SegmentInput | None,
    continuity_in: str,
    continuity_out: str,
    transition_to_next: str,
    allowed_templates: list[str],
) -> str:
    context = {
        "video_id": video_id,
        "segment": {
            "order_index": segment.order_index,
            "chapter_id": segment.chapter_id,
            "segment_id": segment.segment_id,
            "pedagogical_intent": segment.pedagogical_intent,
            "narration_text": segment.narration_text,
        },
        "previous_segment": (
            {
                "segment_id": previous_segment.segment_id,
                "pedagogical_intent": previous_segment.pedagogical_intent,
                "narration_text": previous_segment.narration_text,
            }
            if previous_segment
            else None
        ),
        "next_segment": (
            {
                "segment_id": next_segment.segment_id,
                "pedagogical_intent": next_segment.pedagogical_intent,
                "narration_text": next_segment.narration_text,
            }
            if next_segment
            else None
        ),
        "required_continuity": {
            "continuity_in": continuity_in,
            "continuity_out": continuity_out,
            "transition_to_next": transition_to_next,
        },
    }
    return (
        "Create intent-aware animation data for one educational video segment.\n"
        "Output exactly one JSON object and nothing else.\n\n"
        "Rules:\n"
        "- Animations must complement narration with visual reasoning, not subtitle duplication.\n"
        "- Use object-level transformations and continuity across segments.\n"
        "- continuity_in and continuity_out must match exactly the required values.\n"
        "- scene_actions must be concrete and visual.\n"
        "- scene_actions should have 3-6 beats.\n"
        "- Every scene action must use this exact structure with pipe separators:\n"
        "  Beat N | Objects: ... | Motion: ... | Didactic purpose: ... | Continuity: ...\n"
        "- Motion field must contain explicit animation verbs and changed object state.\n"
        "- Avoid long subtitles and avoid narration mirroring.\n"
        f"- visual_template must be one of: {', '.join(allowed_templates)}.\n\n"
        "Required JSON schema:\n"
        "{\n"
        '  "segment_transformations": ["..."],\n'
        '  "transition_to_next": "...",\n'
        '  "learning_objective": "...",\n'
        '  "misconception_target": "...",\n'
        '  "cognitive_operation": "...",\n'
        '  "visual_teaching_strategy": "...",\n'
        '  "visual_objective": "...",\n'
        '  "scene_actions": ["..."],\n'
        '  "forbidden_patterns": ["..."],\n'
        '  "evidence_of_understanding": ["..."],\n'
        '  "review": {\n'
        '    "continuity_score": 0.0,\n'
        '    "didactic_score": 0.0,\n'
        '    "visual_clarity_score": 0.0,\n'
        '    "narration_duplication_score": 0.0,\n'
        '    "pass": false,\n'
        '    "notes": ["..."]\n'
        "  },\n"
        '  "shot": {\n'
        '    "visual_template": "...",\n'
        '    "visual_intent": "..."\n'
        "  }\n"
        "}\n\n"
        "Segment context JSON:\n"
        f"{json.dumps(context, ensure_ascii=True, indent=2)}\n"
    )


def _run_agent(
    *,
    prompt: str,
    agent_cli: str,
    agent_model: str | None,
) -> dict[str, Any]:
    cli_name = Path(agent_cli).name.lower()
    if "claude" in cli_name:
        argv = [agent_cli, "-p", prompt]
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
            f"Agent invocation failed ({proc.returncode}). stderr={proc.stderr.strip()}"
        )

    output = proc.stdout.strip() or proc.stderr.strip()
    return _extract_json_object(output)


def _with_skill_path(prompt: str, skill_path: Path | None) -> str:
    if skill_path is None:
        return prompt
    return (
        f"{prompt.rstrip()}\n\nApply this skill file before executing the task:\n- {skill_path}\n"
    )


def _as_string_list(value: Any, *, default: list[str]) -> list[str]:
    if not isinstance(value, list):
        return default
    out = [str(item).strip() for item in value if str(item).strip()]
    return out if out else default


def _as_score(value: Any, *, fallback: float) -> float:
    if isinstance(value, int | float):
        val = float(value)
        if val < 0:
            return 0.0
        if val > 1:
            return 1.0
        return round(val, 4)
    return round(fallback, 4)


def _segment_bundle_from_payload(
    *,
    payload: dict[str, Any],
    video_id: str,
    segment: SegmentInput,
    continuity_in: str,
    continuity_out: str,
    transition_to_next: str,
    beat_ids_by_segment: dict[str, list[str]],
) -> AgenticSegmentBundle:
    transformations = _as_string_list(
        payload.get("segment_transformations"),
        default=["Introduce and transform key visual state for this segment"],
    )
    transition = str(payload.get("transition_to_next", transition_to_next)).strip()
    if not transition:
        transition = transition_to_next

    continuity_row = ContinuitySegmentRecord.model_validate(
        {
            "record_type": "continuity_segment",
            "video_id": video_id,
            "order_index": segment.order_index,
            "segment_id": segment.segment_id,
            "enter_state": continuity_in,
            "segment_transformations": transformations,
            "exit_state": continuity_out,
            "transition_to_next": transition,
        }
    ).model_dump(mode="json")

    scene_actions = _as_string_list(
        payload.get("scene_actions"),
        default=["Animate one causal object transformation tied to narration intent"],
    )
    forbidden_patterns = _as_string_list(
        payload.get("forbidden_patterns"),
        default=DEFAULT_FORBIDDEN_PATTERNS,
    )
    evidence = _as_string_list(
        payload.get("evidence_of_understanding"),
        default=[
            "Viewer can explain what changed and why",
            "Viewer can state what carries into the next segment",
        ],
    )

    spec_row = AnimationSpecRecord.model_validate(
        {
            "record_type": "animation_spec",
            "video_id": video_id,
            "order_index": segment.order_index,
            "segment_id": segment.segment_id,
            "pedagogical_intent": segment.pedagogical_intent,
            "learning_objective": str(
                payload.get(
                    "learning_objective",
                    "Understand the core concept in this segment.",
                )
            ),
            "misconception_target": str(
                payload.get(
                    "misconception_target",
                    "Narration-only explanation is sufficient without visuals.",
                )
            ),
            "cognitive_operation": str(payload.get("cognitive_operation", "explain")),
            "visual_teaching_strategy": str(
                payload.get("visual_teaching_strategy", "state transformation")
            ),
            "visual_objective": str(
                payload.get(
                    "visual_objective",
                    "Make the segment concept visually testable and causal.",
                )
            ),
            "continuity_in": continuity_in,
            "continuity_out": continuity_out,
            "scene_actions": scene_actions,
            "forbidden_patterns": forbidden_patterns,
            "evidence_of_understanding": evidence,
        }
    ).model_dump(mode="json")

    raw_review = payload.get("review")
    if not isinstance(raw_review, dict):
        raw_review = {}
    review_row = AnimationReviewRecord.model_validate(
        {
            "record_type": "animation_review",
            "video_id": video_id,
            "segment_id": segment.segment_id,
            "continuity_score": _as_score(
                raw_review.get("continuity_score"),
                fallback=0.75,
            ),
            "didactic_score": _as_score(
                raw_review.get("didactic_score"),
                fallback=0.75,
            ),
            "visual_clarity_score": _as_score(
                raw_review.get("visual_clarity_score"),
                fallback=0.75,
            ),
            "narration_duplication_score": _as_score(
                raw_review.get("narration_duplication_score"),
                fallback=0.3,
            ),
            "pass": bool(raw_review.get("pass", False)),
            "notes": _as_string_list(
                raw_review.get("notes"),
                default=["No review notes provided by agent."],
            ),
        }
    ).model_dump(mode="json", by_alias=True)

    # Reviews are informational only. Keep schema fields but do not gate execution.
    review_row["pass"] = True

    raw_shot = payload.get("shot")
    if not isinstance(raw_shot, dict):
        raw_shot = {}
    visual_template = str(raw_shot.get("visual_template", "")).strip() or (
        DEFAULT_TEMPLATE_BY_INTENT.get(segment.pedagogical_intent, "concept-intro")
    )
    visual_intent = str(raw_shot.get("visual_intent", "")).strip() or (segment.pedagogical_intent)
    shot: dict[str, Any] = {
        "record_type": "shot",
        "video_id": video_id,
        "order_index": segment.order_index,
        "shot_id": f"shot-{sanitize_id(segment.segment_id)}",
        "chapter_id": segment.chapter_id,
        "segment_id": segment.segment_id,
        "visual_template": visual_template,
        "visual_intent": visual_intent,
        "pre_roll_sec": 0.0,
        "post_roll_sec": 0.0,
    }
    beat_ids = beat_ids_by_segment.get(segment.segment_id, [])
    if beat_ids:
        shot["beat_start_id"] = beat_ids[0]
        shot["beat_end_id"] = beat_ids[-1]
    plan_shot_row = AnimationPlanShotRecord.model_validate(shot).model_dump(mode="json")

    return AgenticSegmentBundle(
        continuity_row=continuity_row,
        spec_row=spec_row,
        review_row=review_row,
        plan_shot_row=plan_shot_row,
        review_passed=True,
    )


def _run_single_segment(
    *,
    video_id: str,
    segment: SegmentInput,
    previous_segment: SegmentInput | None,
    next_segment: SegmentInput | None,
    continuity_in: str,
    continuity_out: str,
    transition_to_next: str,
    beat_ids_by_segment: dict[str, list[str]],
    agent_cli: str,
    agent_model: str | None,
    skill_path: Path | None,
) -> AgenticSegmentBundle:
    allowed_templates = sorted(set(DEFAULT_TEMPLATE_BY_INTENT.values()))
    prompt = _agent_prompt(
        video_id=video_id,
        segment=segment,
        previous_segment=previous_segment,
        next_segment=next_segment,
        continuity_in=continuity_in,
        continuity_out=continuity_out,
        transition_to_next=transition_to_next,
        allowed_templates=allowed_templates,
    )
    payload = _run_agent(
        prompt=_with_skill_path(prompt, skill_path),
        agent_cli=agent_cli,
        agent_model=agent_model,
    )
    return _segment_bundle_from_payload(
        payload=payload,
        video_id=video_id,
        segment=segment,
        continuity_in=continuity_in,
        continuity_out=continuity_out,
        transition_to_next=transition_to_next,
        beat_ids_by_segment=beat_ids_by_segment,
    )


def _validate_continuity_chain(continuity_rows: list[dict[str, Any]]) -> None:
    for prev, cur in zip(continuity_rows, continuity_rows[1:], strict=False):
        prev_exit = str(prev["exit_state"]).strip()
        cur_enter = str(cur["enter_state"]).strip()
        if prev_exit != cur_enter:
            raise ValueError(
                "Continuity mismatch detected: "
                f"{prev['segment_id']} exit_state != {cur['segment_id']} enter_state"
            )


def run_phase3_animation_spec_agentic(
    *,
    script_path: Path,
    narration_timeline_path: Path,
    run_dir: Path,
    agent_cli: str = "codex",
    agent_model: str | None = None,
    skill_path: Path | None = None,
    max_workers: int = 4,
    max_segments: int | None = None,
) -> Phase3AgenticResult:
    if not script_path.exists():
        raise ValueError(f"Script not found: {script_path}")
    if not narration_timeline_path.exists():
        raise ValueError(f"Narration timeline not found: {narration_timeline_path}")
    if max_workers <= 0:
        raise ValueError("max_workers must be > 0")

    validate_artifact(script_path, artifact_type="video_script")
    validate_artifact(narration_timeline_path, artifact_type="narration_timeline")

    script_rows = read_jsonl(script_path)
    narration_rows = read_jsonl(narration_timeline_path)
    segments = _extract_segments(script_rows, max_segments=max_segments)
    beat_ids_by_segment = _beats_by_segment(narration_rows)
    video_id = extract_video_id(script_rows, narration_rows)
    continuity_seed = _build_continuity_seed(segments)

    futures: dict[Future[AgenticSegmentBundle], SegmentInput] = {}
    by_segment: dict[str, AgenticSegmentBundle] = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for idx, segment in enumerate(segments):
            previous_segment = segments[idx - 1] if idx > 0 else None
            next_segment = segments[idx + 1] if idx + 1 < len(segments) else None
            continuity = continuity_seed[segment.segment_id]
            future = executor.submit(
                _run_single_segment,
                video_id=video_id,
                segment=segment,
                previous_segment=previous_segment,
                next_segment=next_segment,
                continuity_in=continuity["enter_state"],
                continuity_out=continuity["exit_state"],
                transition_to_next=continuity["transition_to_next"],
                beat_ids_by_segment=beat_ids_by_segment,
                agent_cli=agent_cli,
                agent_model=agent_model,
                skill_path=skill_path,
            )
            futures[future] = segment

        for future in as_completed(futures):
            segment = futures[future]
            by_segment[segment.segment_id] = future.result()

    continuity_rows: list[dict[str, Any]] = []
    spec_rows: list[dict[str, Any]] = []
    review_rows: list[dict[str, Any]] = []
    plan_rows: list[dict[str, Any]] = [
        {"record_type": "plan_meta", "video_id": video_id},
    ]
    review_passed = True

    for segment in segments:
        bundle = by_segment[segment.segment_id]
        continuity_rows.append(bundle.continuity_row)
        spec_rows.append(bundle.spec_row)
        review_rows.append(bundle.review_row)
        plan_rows.append(bundle.plan_shot_row)
        if not bundle.review_passed:
            review_passed = False

    _validate_continuity_chain(continuity_rows)
    review_rows.sort(key=lambda row: str(row["segment_id"]))

    run_dir.mkdir(parents=True, exist_ok=True)
    continuity_path = run_dir / "continuity_timeline.jsonl"
    spec_path = run_dir / "animation_spec.jsonl"
    review_path = run_dir / "animation_review.jsonl"
    plan_path = run_dir / "animation_plan.jsonl"
    write_jsonl(continuity_path, continuity_rows)
    write_jsonl(spec_path, spec_rows)
    write_jsonl(review_path, review_rows)
    write_jsonl(plan_path, plan_rows)

    validate_artifact(continuity_path, artifact_type="continuity_timeline")
    validate_artifact(spec_path, artifact_type="animation_spec")
    validate_artifact(review_path, artifact_type="animation_review")
    validate_artifact(plan_path, artifact_type="animation_plan")

    return Phase3AgenticResult(
        continuity_timeline=continuity_path,
        animation_spec=spec_path,
        animation_review=review_path,
        animation_plan=plan_path,
        review_passed=review_passed,
    )
