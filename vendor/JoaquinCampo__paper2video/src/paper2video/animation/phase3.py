"""Phase-3 continuity/spec/review/plan generation."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from paper2video.contracts.io import (
    SCRIPT_RECORD_TYPES,
    extract_video_id,
    read_jsonl,
    sanitize_id,
    validate_artifact,
    write_jsonl,
)


@dataclass(frozen=True)
class SegmentInput:
    order_index: int
    chapter_id: str
    segment_id: str
    narration_text: str
    pedagogical_intent: str


@dataclass(frozen=True)
class Phase3Result:
    continuity_timeline: Path
    animation_spec: Path
    animation_review: Path
    animation_plan: Path
    review_passed: bool


INTENT_PROFILES: dict[str, dict[str, object]] = {
    "hook": {
        "learning_objective": "Understand the core question and expected payoff.",
        "misconception_target": "This is only hype and not a concrete learning task.",
        "cognitive_operation": "predict",
        "visual_teaching_strategy": "contrast reveal",
        "visual_template": "title-hook",
        "action_starters": [
            "Stage a visual contrast between naive expectation and observed behavior",
            "Reveal one high-salience variable controlling the phenomenon",
            "Animate a curiosity gap that will be closed in later segments",
        ],
    },
    "orientation": {
        "learning_objective": "Identify the setup, variables, and scope of the segment.",
        "misconception_target": "Details are disconnected and have no governing structure.",
        "cognitive_operation": "organize",
        "visual_teaching_strategy": "state map",
        "visual_template": "concept-intro",
        "action_starters": [
            "Lay out the scene objects and their roles",
            "Bind each object to one concise visual cue",
            "Animate the relationship graph among the main entities",
        ],
    },
    "motivation": {
        "learning_objective": "Understand why the method matters before details.",
        "misconception_target": "Current baselines already solve this fully.",
        "cognitive_operation": "compare",
        "visual_teaching_strategy": "problem-contrast",
        "visual_template": "problem-contrast",
        "action_starters": [
            "Animate baseline behavior and highlight failure mode",
            "Overlay target behavior as a contrasting trajectory",
            "Emphasize the gap the method needs to close",
        ],
    },
    "mechanism-intuition": {
        "learning_objective": "Build causal intuition for how the mechanism works.",
        "misconception_target": "The behavior is random and not mechanistically grounded.",
        "cognitive_operation": "trace-causality",
        "visual_teaching_strategy": "mechanism flow",
        "visual_template": "mechanism-flow",
        "action_starters": [
            "Animate directional flow through each mechanism stage",
            "Show which variable updates cause downstream effects",
            "Highlight conserved structure across iterations",
        ],
    },
    "mechanism-formal": {
        "learning_objective": "Map equations to the underlying process.",
        "misconception_target": "Formal notation is detached from model behavior.",
        "cognitive_operation": "map-symbol-to-process",
        "visual_teaching_strategy": "equation build",
        "visual_template": "equation-build",
        "action_starters": [
            "Build the equation term-by-term with semantic anchoring",
            "Animate correspondence between symbols and visual objects",
            "Show effect of parameter change on the computed output",
        ],
    },
    "toy-example": {
        "learning_objective": "Ground abstract concepts through a small worked case.",
        "misconception_target": "The concept only works in large-scale settings.",
        "cognitive_operation": "instantiate",
        "visual_teaching_strategy": "worked example",
        "visual_template": "worked-example",
        "action_starters": [
            "Instantiate a minimal example with concrete values",
            "Step through updates and track intermediate states",
            "Summarize what scales from toy case to full setting",
        ],
    },
    "evidence": {
        "learning_objective": "Interpret empirical signals correctly.",
        "misconception_target": "Any metric bump proves full generalization.",
        "cognitive_operation": "interpret",
        "visual_teaching_strategy": "results trajectory",
        "visual_template": "results-plot",
        "action_starters": [
            "Animate train and test curves with aligned time axis",
            "Mark phase boundaries where behavior changes qualitatively",
            "Highlight the delayed transition relevant to the claim",
        ],
    },
    "limitation": {
        "learning_objective": "Understand scope boundaries and failure cases.",
        "misconception_target": "The method works uniformly on all tasks.",
        "cognitive_operation": "boundary-check",
        "visual_teaching_strategy": "counterexample framing",
        "visual_template": "limitations-callout",
        "action_starters": [
            "Show where assumptions break under shifted conditions",
            "Animate a counterexample trajectory against expected behavior",
            "Annotate practical boundaries for safe interpretation",
        ],
    },
    "recap": {
        "learning_objective": "Consolidate causal chain and retained takeaways.",
        "misconception_target": "The segment was a list of unrelated facts.",
        "cognitive_operation": "synthesize",
        "visual_teaching_strategy": "summary board",
        "visual_template": "recap-summary",
        "action_starters": [
            "Collapse prior visuals into a compact causal map",
            "Trace one end-to-end storyline through retained objects",
            "Pin the segment takeaway that carries forward",
        ],
    },
    "transition": {
        "learning_objective": "Prepare context transfer into the next segment.",
        "misconception_target": "Next segment starts with unrelated assumptions.",
        "cognitive_operation": "bridge",
        "visual_teaching_strategy": "state handoff",
        "visual_template": "transition-bridge",
        "action_starters": [
            "Freeze stable objects that persist into the next scene",
            "Fade non-essential elements while preserving anchors",
            "Point visual attention toward the next evolving variable",
        ],
    },
}

DEFAULT_PROFILE: dict[str, object] = {
    "learning_objective": "Understand the key concept introduced in this segment.",
    "misconception_target": "Narration alone is enough without visual structure.",
    "cognitive_operation": "explain",
    "visual_teaching_strategy": "concept framing",
    "visual_template": "concept-intro",
    "action_starters": [
        "Introduce core entities and how they relate",
        "Animate the main process change through the segment",
        "Consolidate the updated state for the next segment",
    ],
}

DEFAULT_FORBIDDEN_PATTERNS = [
    "long prose paragraphs",
    "full sentence subtitle mirrors narration",
    "static scene with no causal transformation",
]


def _segment_topic(text: str) -> str:
    words = [w for w in re.findall(r"[A-Za-z0-9]+", text.lower()) if len(w) >= 3]
    if not words:
        return "core concept"
    return " ".join(words[:4])


def _extract_segments(rows: list[dict[str, object]]) -> list[SegmentInput]:
    out: list[SegmentInput] = []
    for index, row in enumerate(rows, start=1):
        if row.get("record_type") not in SCRIPT_RECORD_TYPES:
            continue
        order_index = row.get("order_index")
        chapter_id = row.get("chapter_id")
        segment_id = row.get("segment_id")
        narration_text = row.get("narration_text")
        pedagogical_intent = row.get("pedagogical_intent")

        if not isinstance(order_index, int):
            raise ValueError(f"script row {index}: order_index must be int")
        if not isinstance(chapter_id, str) or not chapter_id:
            raise ValueError(f"script row {index}: chapter_id must be non-empty string")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"script row {index}: segment_id must be non-empty string")
        if not isinstance(narration_text, str) or not narration_text.strip():
            raise ValueError(f"script row {index}: narration_text must be non-empty string")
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
    out.sort(key=lambda row: row.order_index)
    if not out:
        raise ValueError("No narration segments found in video_script.jsonl")
    return out


def _beats_by_segment(narration_rows: list[dict[str, object]]) -> dict[str, list[str]]:
    out: dict[str, list[tuple[float, str]]] = {}
    for index, row in enumerate(narration_rows, start=1):
        if row.get("record_type") != "beat":
            continue
        segment_id = row.get("segment_id")
        beat_id = row.get("beat_id")
        start_sec = row.get("start_sec")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"narration row {index}: segment_id must be non-empty")
        if not isinstance(beat_id, str) or not beat_id:
            raise ValueError(f"narration row {index}: beat_id must be non-empty")
        if not isinstance(start_sec, int | float):
            raise ValueError(f"narration row {index}: start_sec must be numeric")
        out.setdefault(segment_id, []).append((float(start_sec), beat_id))

    by_segment: dict[str, list[str]] = {}
    for segment_id, pairs in out.items():
        pairs.sort(key=lambda item: item[0])
        by_segment[segment_id] = [beat_id for _, beat_id in pairs]
    return by_segment


def _profile(intent: str) -> dict[str, object]:
    return INTENT_PROFILES.get(intent, DEFAULT_PROFILE)


def _build_continuity_rows(
    *,
    video_id: str,
    segments: list[SegmentInput],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    previous_exit_state = "empty instructional canvas"

    for idx, segment in enumerate(segments):
        topic = _segment_topic(segment.narration_text)
        profile = _profile(segment.pedagogical_intent)
        starters = profile["action_starters"]
        assert isinstance(starters, list)
        transformations = [
            f"{starters[0]} around {topic}",
            f"{starters[1]} with persistent anchors from prior state",
        ]
        exit_state = f"{segment.pedagogical_intent} state anchored on {topic}"
        next_segment = segments[idx + 1] if idx + 1 < len(segments) else None
        transition = (
            f"carry anchor objects into {next_segment.segment_id}"
            if next_segment
            else "fade to summary lock"
        )

        rows.append(
            {
                "record_type": "continuity_segment",
                "video_id": video_id,
                "order_index": segment.order_index,
                "segment_id": segment.segment_id,
                "enter_state": previous_exit_state,
                "segment_transformations": transformations,
                "exit_state": exit_state,
                "transition_to_next": transition,
            }
        )
        previous_exit_state = exit_state

    return rows


def _build_initial_spec_rows(
    *,
    video_id: str,
    segments: list[SegmentInput],
    continuity_rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    continuity_by_segment = {row["segment_id"]: row for row in continuity_rows}
    rows: list[dict[str, object]] = []
    for segment in segments:
        profile = _profile(segment.pedagogical_intent)
        continuity = continuity_by_segment[segment.segment_id]
        starters = profile["action_starters"]
        assert isinstance(starters, list)
        topic = _segment_topic(segment.narration_text)

        rows.append(
            {
                "record_type": "animation_spec",
                "video_id": video_id,
                "order_index": segment.order_index,
                "segment_id": segment.segment_id,
                "pedagogical_intent": segment.pedagogical_intent,
                "learning_objective": profile["learning_objective"],
                "misconception_target": profile["misconception_target"],
                "cognitive_operation": profile["cognitive_operation"],
                "visual_teaching_strategy": profile["visual_teaching_strategy"],
                "visual_objective": f"Make {topic} visually testable and causally clear",
                "continuity_in": continuity["enter_state"],
                "continuity_out": continuity["exit_state"],
                "scene_actions": [
                    f"{starters[0]} using geometric objects, not prose subtitles",
                    f"{starters[1]} with temporal emphasis on causal direction",
                    f"{starters[2]} and lock final state for transition",
                ],
                "forbidden_patterns": DEFAULT_FORBIDDEN_PATTERNS,
                "evidence_of_understanding": [
                    "Viewer can describe what changed and why it changed",
                    "Viewer can identify which state is inherited by the next segment",
                ],
            }
        )
    return rows


def _build_review_rows(
    *,
    video_id: str,
    segments: list[SegmentInput],
) -> list[dict[str, object]]:
    """Emit placeholder review rows (quality gates are not yet implemented)."""
    return [
        {
            "record_type": "animation_review",
            "video_id": video_id,
            "segment_id": segment.segment_id,
            "continuity_score": 1.0,
            "didactic_score": 1.0,
            "visual_clarity_score": 1.0,
            "narration_duplication_score": 0.0,
            "pass": True,
            "notes": ["Placeholder review; quality gates not yet implemented."],
        }
        for segment in segments
    ]


def _build_animation_plan_rows(
    *,
    video_id: str,
    segments: list[SegmentInput],
    spec_rows: list[dict[str, object]],
    beat_ids_by_segment: dict[str, list[str]],
) -> list[dict[str, object]]:
    spec_by_segment = {row["segment_id"]: row for row in spec_rows}
    out: list[dict[str, object]] = [{"record_type": "plan_meta", "video_id": video_id}]
    for segment in segments:
        spec = spec_by_segment[segment.segment_id]
        profile = _profile(segment.pedagogical_intent)
        template = profile["visual_template"]
        assert isinstance(template, str)

        shot: dict[str, object] = {
            "record_type": "shot",
            "video_id": video_id,
            "order_index": segment.order_index,
            "shot_id": f"shot-{sanitize_id(segment.segment_id)}",
            "chapter_id": segment.chapter_id,
            "segment_id": segment.segment_id,
            "visual_template": template,
            "visual_intent": str(spec["pedagogical_intent"]),
            "pre_roll_sec": 0.0,
            "post_roll_sec": 0.0,
        }
        beat_ids = beat_ids_by_segment.get(segment.segment_id, [])
        if beat_ids:
            shot["beat_start_id"] = beat_ids[0]
            shot["beat_end_id"] = beat_ids[-1]
        out.append(shot)
    return out


def run_phase3_animation_spec(
    *,
    script_path: Path,
    narration_timeline_path: Path,
    run_dir: Path,
) -> Phase3Result:
    if not script_path.exists():
        raise ValueError(f"Script not found: {script_path}")
    if not narration_timeline_path.exists():
        raise ValueError(f"Narration timeline not found: {narration_timeline_path}")

    validate_artifact(script_path, artifact_type="video_script")
    validate_artifact(narration_timeline_path, artifact_type="narration_timeline")

    script_rows = read_jsonl(script_path)
    narration_rows = read_jsonl(narration_timeline_path)
    video_id = extract_video_id(script_rows, narration_rows)
    segments = _extract_segments(script_rows)
    beat_ids_by_segment = _beats_by_segment(narration_rows)

    continuity_rows = _build_continuity_rows(video_id=video_id, segments=segments)
    spec_rows = _build_initial_spec_rows(
        video_id=video_id,
        segments=segments,
        continuity_rows=continuity_rows,
    )
    review_rows = _build_review_rows(video_id=video_id, segments=segments)
    plan_rows = _build_animation_plan_rows(
        video_id=video_id,
        segments=segments,
        spec_rows=spec_rows,
        beat_ids_by_segment=beat_ids_by_segment,
    )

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

    return Phase3Result(
        continuity_timeline=continuity_path,
        animation_spec=spec_path,
        animation_review=review_path,
        animation_plan=plan_path,
        review_passed=True,
    )
