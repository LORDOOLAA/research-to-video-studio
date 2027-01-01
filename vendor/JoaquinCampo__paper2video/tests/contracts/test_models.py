from __future__ import annotations

import json
from pathlib import Path

import pytest

from paper2video.contracts.io import ArtifactType, validate_artifact, write_jsonl

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.mark.parametrize(
    ("artifact_type", "filename"),
    [
        ("video_script", "video_script.jsonl"),
        ("narration_timeline", "narration_timeline.jsonl"),
        ("continuity_timeline", "continuity_timeline.jsonl"),
        ("animation_spec", "animation_spec.jsonl"),
        ("animation_review", "animation_review.jsonl"),
        ("animation_plan", "animation_plan.jsonl"),
        ("scene_timeline", "scene_timeline.jsonl"),
        ("qa_report", "qa_report.json"),
        ("run_manifest", "run_manifest.json"),
    ],
)
def test_validate_artifact_happy_path(artifact_type: ArtifactType, filename: str) -> None:
    result = validate_artifact(FIXTURES_DIR / filename, artifact_type=artifact_type)
    assert result is not None


def test_validate_video_script_requires_meta_first(tmp_path: Path) -> None:
    bad: list[dict[str, object]] = [
        {
            "record_type": "segment",
            "order_index": 10,
            "chapter_id": "c1",
            "segment_id": "c1-s1",
            "narration_text": "x",
            "pedagogical_intent": "orientation",
        }
    ]
    path = tmp_path / "video_script.jsonl"
    write_jsonl(path, bad)

    with pytest.raises(ValueError):
        validate_artifact(path, artifact_type="video_script")


def test_validate_animation_spec_requires_non_empty_actions(tmp_path: Path) -> None:
    bad: list[dict[str, object]] = [
        {
            "record_type": "animation_spec",
            "video_id": "v1",
            "order_index": 10,
            "segment_id": "c1-s1",
            "pedagogical_intent": "orientation",
            "learning_objective": "lo",
            "misconception_target": "mt",
            "cognitive_operation": "co",
            "visual_teaching_strategy": "vts",
            "visual_objective": "vo",
            "continuity_in": "in",
            "continuity_out": "out",
            "scene_actions": [],
            "forbidden_patterns": [],
            "evidence_of_understanding": [],
        }
    ]
    path = tmp_path / "animation_spec.jsonl"
    write_jsonl(path, bad)

    with pytest.raises(ValueError):
        validate_artifact(path, artifact_type="animation_spec")


def test_validate_scene_timeline_rejects_negative_duration(tmp_path: Path) -> None:
    bad: list[dict[str, object]] = [
        {
            "record_type": "scene_timeline_meta",
            "video_id": "v1",
            "generated_at": "2026-02-11T00:00:00Z",
            "source_narration_timeline": "narration_timeline.jsonl",
            "source_animation_plan": "animation_plan.jsonl",
        },
        {
            "record_type": "scene_timing",
            "video_id": "v1",
            "order_index": 10,
            "scene_id": "scene-s1",
            "shot_id": "s1",
            "chapter_id": "c1",
            "segment_id": "c1-s1",
            "start_sec": 4.0,
            "end_sec": 2.0,
            "run_time_sec": 2.0,
            "visual_template": "concept-intro",
            "visual_intent": "orientation",
        },
    ]
    path = tmp_path / "scene_timeline.jsonl"
    write_jsonl(path, bad)

    with pytest.raises(ValueError):
        validate_artifact(path, artifact_type="scene_timeline")


def test_validate_animation_review_rejects_out_of_range_score(tmp_path: Path) -> None:
    bad: list[dict[str, object]] = [
        {
            "record_type": "animation_review",
            "video_id": "v1",
            "segment_id": "c1-s1",
            "continuity_score": 1.2,
            "didactic_score": 0.9,
            "visual_clarity_score": 0.9,
            "narration_duplication_score": 0.2,
            "pass": True,
            "notes": ["n1"],
        }
    ]
    path = tmp_path / "animation_review.jsonl"
    write_jsonl(path, bad)

    with pytest.raises(ValueError):
        validate_artifact(path, artifact_type="animation_review")


def test_write_jsonl_round_trip(tmp_path: Path) -> None:
    records: list[dict[str, object]] = [{"record_type": "timeline_meta", "video_id": "v1"}]
    path = tmp_path / "round_trip.jsonl"
    write_jsonl(path, records)

    payload = path.read_text(encoding="utf-8").strip()
    assert json.loads(payload) == records[0]
