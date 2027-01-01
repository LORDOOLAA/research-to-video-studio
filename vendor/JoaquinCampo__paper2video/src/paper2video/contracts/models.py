"""Artifact contracts for the paper2video pipeline."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


class StrictModel(BaseModel):
    """Base model with strict extra-field policy."""

    model_config = ConfigDict(extra="forbid")


class VideoMetaRecord(StrictModel):
    record_type: Literal["video_meta"]
    video_id: str
    paper: dict[str, Any]
    primary_thesis: str


class ScriptNarrationRecord(StrictModel):
    record_type: Literal["chapter", "segment", "bridge", "recap", "outro"]
    order_index: int
    chapter_id: str
    segment_id: str
    narration_text: str
    pedagogical_intent: str


VideoScriptRow = VideoMetaRecord | ScriptNarrationRecord


class TimelineMetaRecord(StrictModel):
    record_type: Literal["timeline_meta"]
    video_id: str
    generator: str | None = None
    generated_at: str | None = None
    model_name: str | None = None
    granularity: str | None = None


class BeatRecord(StrictModel):
    record_type: Literal["beat"]
    video_id: str
    segment_id: str
    beat_id: str
    start_sec: float
    end_sec: float
    text: str
    kind: Literal["sentence", "word", "marker"] | None = None

    @model_validator(mode="after")
    def validate_window(self) -> BeatRecord:
        if self.end_sec < self.start_sec:
            raise ValueError("end_sec must be >= start_sec")
        return self


NarrationTimelineRow = TimelineMetaRecord | BeatRecord


class ContinuitySegmentRecord(StrictModel):
    record_type: Literal["continuity_segment"] = "continuity_segment"
    video_id: str
    order_index: int
    segment_id: str
    enter_state: str
    segment_transformations: list[str] = Field(min_length=1)
    exit_state: str
    transition_to_next: str


class AnimationSpecRecord(StrictModel):
    record_type: Literal["animation_spec"] = "animation_spec"
    video_id: str
    order_index: int
    segment_id: str
    pedagogical_intent: str
    learning_objective: str
    misconception_target: str
    cognitive_operation: str
    visual_teaching_strategy: str
    visual_objective: str
    continuity_in: str
    continuity_out: str
    scene_actions: list[str] = Field(min_length=1)
    forbidden_patterns: list[str]
    evidence_of_understanding: list[str]


class AnimationReviewRecord(StrictModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    record_type: Literal["animation_review"] = "animation_review"
    video_id: str
    segment_id: str
    continuity_score: float = Field(ge=0.0, le=1.0)
    didactic_score: float = Field(ge=0.0, le=1.0)
    visual_clarity_score: float = Field(ge=0.0, le=1.0)
    narration_duplication_score: float = Field(ge=0.0, le=1.0)
    pass_: bool = Field(alias="pass")
    notes: list[str]


class AnimationPlanMetaRecord(StrictModel):
    record_type: Literal["plan_meta"]
    video_id: str


class AnimationPlanShotRecord(StrictModel):
    record_type: Literal["shot"]
    video_id: str
    order_index: int
    shot_id: str
    chapter_id: str
    segment_id: str
    visual_template: str
    visual_intent: str
    beat_start_id: str | None = None
    beat_end_id: str | None = None
    pre_roll_sec: float = Field(default=0.0, ge=0.0)
    post_roll_sec: float = Field(default=0.0, ge=0.0)


AnimationPlanRow = AnimationPlanMetaRecord | AnimationPlanShotRecord


class SceneTimelineMetaRecord(StrictModel):
    record_type: Literal["scene_timeline_meta"]
    video_id: str
    generated_at: str
    source_narration_timeline: str
    source_animation_plan: str


class SceneTimingRecord(StrictModel):
    record_type: Literal["scene_timing"]
    video_id: str
    order_index: int
    scene_id: str
    shot_id: str
    chapter_id: str
    segment_id: str
    start_sec: float
    end_sec: float
    run_time_sec: float
    visual_template: str
    visual_intent: str
    beat_start_id: str | None = None
    beat_end_id: str | None = None

    @model_validator(mode="after")
    def validate_window(self) -> SceneTimingRecord:
        if self.end_sec < self.start_sec:
            raise ValueError("end_sec must be >= start_sec")
        if self.run_time_sec <= 0:
            raise ValueError("run_time_sec must be > 0")
        return self


SceneTimelineRow = SceneTimelineMetaRecord | SceneTimingRecord


class QaReport(StrictModel):
    status: Literal["passed", "failed"]
    sync_tolerance_sec: float = Field(ge=0.0)
    max_scene_audio_mismatch_sec: float = Field(ge=0.0)
    checks: dict[str, Any]
    failures: list[Any]


StepState = Literal["pending", "running", "completed", "failed", "skipped"]


class RunManifest(StrictModel):
    run_id: str
    paper_input: str
    started_at: str
    finished_at: str
    status: Literal["running", "completed", "failed"] | None = None
    failed_step: str | None = None
    step_states: dict[str, StepState]
    step_metrics: dict[str, dict[str, Any]] = Field(default_factory=dict)
    artifacts: dict[str, str]
    logs_dir: str | None = None


def _ensure_strictly_increasing(values: list[int], label: str) -> None:
    for prev, current in zip(values, values[1:], strict=False):
        if current <= prev:
            raise ValueError(f"{label} must be strictly increasing")


def _ensure_unique(values: list[str], label: str) -> None:
    if len(values) != len(set(values)):
        raise ValueError(f"{label} must be unique")


def validate_video_script_rows(rows: list[dict[str, Any]]) -> list[VideoScriptRow]:
    if not rows:
        raise ValueError("video_script.jsonl cannot be empty")

    out: list[VideoScriptRow] = [VideoMetaRecord.model_validate(rows[0])]
    body = [ScriptNarrationRecord.model_validate(row) for row in rows[1:]]
    _ensure_strictly_increasing([row.order_index for row in body], "order_index")
    _ensure_unique([row.segment_id for row in body], "segment_id")
    out.extend(body)
    return out


def validate_narration_timeline_rows(
    rows: list[dict[str, Any]],
) -> list[NarrationTimelineRow]:
    if not rows:
        raise ValueError("narration_timeline.jsonl cannot be empty")

    out: list[NarrationTimelineRow] = [TimelineMetaRecord.model_validate(rows[0])]
    beats = [BeatRecord.model_validate(row) for row in rows[1:]]
    _ensure_unique([row.beat_id for row in beats], "beat_id")
    _ensure_strictly_increasing([int(row.start_sec * 1000) for row in beats], "start_sec")
    out.extend(beats)
    return out


def validate_continuity_timeline_rows(
    rows: list[dict[str, Any]],
) -> list[ContinuitySegmentRecord]:
    if not rows:
        raise ValueError("continuity_timeline.jsonl cannot be empty")

    out = [ContinuitySegmentRecord.model_validate(row) for row in rows]
    _ensure_strictly_increasing([row.order_index for row in out], "order_index")
    _ensure_unique([row.segment_id for row in out], "segment_id")
    return out


def validate_animation_spec_rows(
    rows: list[dict[str, Any]],
) -> list[AnimationSpecRecord]:
    if not rows:
        raise ValueError("animation_spec.jsonl cannot be empty")

    out = [AnimationSpecRecord.model_validate(row) for row in rows]
    _ensure_strictly_increasing([row.order_index for row in out], "order_index")
    _ensure_unique([row.segment_id for row in out], "segment_id")
    return out


def validate_animation_review_rows(
    rows: list[dict[str, Any]],
) -> list[AnimationReviewRecord]:
    if not rows:
        raise ValueError("animation_review.jsonl cannot be empty")

    out = [AnimationReviewRecord.model_validate(row) for row in rows]
    _ensure_unique([row.segment_id for row in out], "segment_id")
    return out


def validate_animation_plan_rows(rows: list[dict[str, Any]]) -> list[AnimationPlanRow]:
    if not rows:
        raise ValueError("animation_plan.jsonl cannot be empty")

    out: list[AnimationPlanRow] = [AnimationPlanMetaRecord.model_validate(rows[0])]
    shots = [AnimationPlanShotRecord.model_validate(row) for row in rows[1:]]
    _ensure_strictly_increasing([row.order_index for row in shots], "order_index")
    _ensure_unique([row.shot_id for row in shots], "shot_id")
    out.extend(shots)
    return out


def validate_scene_timeline_rows(rows: list[dict[str, Any]]) -> list[SceneTimelineRow]:
    if not rows:
        raise ValueError("scene_timeline.jsonl cannot be empty")

    out: list[SceneTimelineRow] = [SceneTimelineMetaRecord.model_validate(rows[0])]
    scenes = [SceneTimingRecord.model_validate(row) for row in rows[1:]]
    _ensure_strictly_increasing([row.order_index for row in scenes], "order_index")
    _ensure_unique([row.scene_id for row in scenes], "scene_id")
    out.extend(scenes)
    return out


def rethrow_as_value_error(error: ValidationError) -> None:
    raise ValueError(str(error)) from error
