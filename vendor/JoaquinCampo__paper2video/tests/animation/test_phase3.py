from __future__ import annotations

import json
from pathlib import Path

from paper2video.animation.phase3 import run_phase3_animation_spec
from paper2video.contracts.io import validate_artifact, write_jsonl

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_run_phase3_animation_spec_creates_all_artifacts(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    result = run_phase3_animation_spec(
        script_path=FIXTURES_DIR / "video_script.jsonl",
        narration_timeline_path=FIXTURES_DIR / "narration_timeline.jsonl",
        run_dir=run_dir,
    )

    assert result.review_passed is True
    assert result.continuity_timeline.exists()
    assert result.animation_spec.exists()
    assert result.animation_review.exists()
    assert result.animation_plan.exists()

    validate_artifact(result.continuity_timeline, artifact_type="continuity_timeline")
    validate_artifact(result.animation_spec, artifact_type="animation_spec")
    validate_artifact(result.animation_review, artifact_type="animation_review")
    validate_artifact(result.animation_plan, artifact_type="animation_plan")


def test_phase3_continuity_chains_exit_into_next_enter(tmp_path: Path) -> None:
    script_path = tmp_path / "video_script.jsonl"
    narration_path = tmp_path / "narration_timeline.jsonl"
    run_dir = tmp_path / "run"

    write_jsonl(
        script_path,
        [
            {
                "record_type": "video_meta",
                "video_id": "v1",
                "paper": {"url": "https://arxiv.org/abs/2201.02177"},
                "primary_thesis": "demo",
            },
            {
                "record_type": "segment",
                "order_index": 10,
                "chapter_id": "c1",
                "segment_id": "c1-s1",
                "narration_text": "First segment introduces setup and variables.",
                "pedagogical_intent": "orientation",
            },
            {
                "record_type": "segment",
                "order_index": 20,
                "chapter_id": "c1",
                "segment_id": "c1-s2",
                "narration_text": "Second segment explains mechanism flow.",
                "pedagogical_intent": "mechanism-intuition",
            },
        ],
    )
    write_jsonl(
        narration_path,
        [
            {"record_type": "timeline_meta", "video_id": "v1"},
            {
                "record_type": "beat",
                "video_id": "v1",
                "segment_id": "c1-s1",
                "beat_id": "b1",
                "start_sec": 0.0,
                "end_sec": 1.0,
                "text": "first",
            },
            {
                "record_type": "beat",
                "video_id": "v1",
                "segment_id": "c1-s2",
                "beat_id": "b2",
                "start_sec": 1.0,
                "end_sec": 2.0,
                "text": "second",
            },
        ],
    )

    result = run_phase3_animation_spec(
        script_path=script_path,
        narration_timeline_path=narration_path,
        run_dir=run_dir,
    )
    continuity_rows = [
        json.loads(line)
        for line in result.continuity_timeline.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    first = continuity_rows[0]
    second = continuity_rows[1]
    assert second["enter_state"] == first["exit_state"]


def test_phase3_review_passed_is_always_true(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    result = run_phase3_animation_spec(
        script_path=FIXTURES_DIR / "video_script.jsonl",
        narration_timeline_path=FIXTURES_DIR / "narration_timeline.jsonl",
        run_dir=run_dir,
    )
    assert result.review_passed is True
