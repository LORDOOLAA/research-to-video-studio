"""End-to-end smoke test: phase3 → phase4 with contract validation at each boundary.

Verifies that the refactored shared utilities (sanitize_id, extract_video_id,
iso_now_utc, SCRIPT_RECORD_TYPES, read_jsonl, write_jsonl) wire together
correctly across modules after the cleanup.
"""

from __future__ import annotations

import json
from pathlib import Path

from paper2video.animation.phase3 import run_phase3_animation_spec
from paper2video.contracts.io import (
    SCRIPT_RECORD_TYPES,
    extract_video_id,
    iso_now_utc,
    read_jsonl,
    sanitize_id,
    validate_artifact,
    write_jsonl,
)
from paper2video.timing.phase4 import run_phase4_scene_timeline

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def test_shared_utilities_produce_consistent_results() -> None:
    """Verify the canonical shared utilities work correctly."""
    assert sanitize_id("hello world!") == "hello-world"
    assert sanitize_id("") == "item"
    assert sanitize_id("a.b-c_d") == "a.b-c_d"

    rows = [{"record_type": "video_meta", "video_id": "test-123"}]
    assert extract_video_id(rows) == "test-123"
    assert extract_video_id([{"other": "data"}]) == "unknown-video-id"

    ts = iso_now_utc()
    assert ts.endswith("Z")
    assert "+" not in ts

    assert "segment" in SCRIPT_RECORD_TYPES
    assert "chapter" in SCRIPT_RECORD_TYPES


def test_read_write_jsonl_roundtrip(tmp_path: Path) -> None:
    """Verify the canonical read/write_jsonl roundtrips correctly."""
    records = [{"a": 1, "b": "two"}, {"a": 2, "b": "three"}]
    path = tmp_path / "test.jsonl"
    write_jsonl(path, records)

    loaded = read_jsonl(path)
    assert loaded == records

    raw = path.read_text(encoding="utf-8")
    lines = [line for line in raw.splitlines() if line.strip()]
    assert len(lines) == 2
    assert json.loads(lines[0]) == records[0]


def test_phase3_to_phase4_chain(tmp_path: Path) -> None:
    """Run phase3 → phase4 end-to-end and validate all artifacts."""
    phase3_dir = tmp_path / "phase3"
    phase4_dir = tmp_path / "phase4"

    # Phase 3: generate animation spec from fixtures
    p3 = run_phase3_animation_spec(
        script_path=FIXTURES_DIR / "video_script.jsonl",
        narration_timeline_path=FIXTURES_DIR / "narration_timeline.jsonl",
        run_dir=phase3_dir,
    )
    assert p3.review_passed is True
    for artifact_path, artifact_type in [
        (p3.continuity_timeline, "continuity_timeline"),
        (p3.animation_spec, "animation_spec"),
        (p3.animation_review, "animation_review"),
        (p3.animation_plan, "animation_plan"),
    ]:
        assert artifact_path.exists(), f"Missing: {artifact_path}"
        validate_artifact(artifact_path, artifact_type=artifact_type)

    # Phase 4: compile scene timeline from phase 3 outputs
    p4 = run_phase4_scene_timeline(
        narration_timeline_path=FIXTURES_DIR / "narration_timeline.jsonl",
        animation_plan_path=p3.animation_plan,
        run_dir=phase4_dir,
    )
    assert p4.scene_timeline.exists()
    assert p4.scene_timeline_fixed.exists()
    assert p4.qa_report.exists()
    validate_artifact(p4.scene_timeline, artifact_type="scene_timeline")
    validate_artifact(p4.scene_timeline_fixed, artifact_type="scene_timeline")
    validate_artifact(p4.qa_report, artifact_type="qa_report")

    # Verify the scene timeline references the correct video_id
    scene_rows = read_jsonl(p4.scene_timeline)
    meta = [r for r in scene_rows if r.get("record_type") == "scene_timeline_meta"]
    assert len(meta) == 1
    assert meta[0]["video_id"] == "arxiv-2201.02177"

    # Verify timing rows exist and have positive durations
    timing_rows = [r for r in scene_rows if r.get("record_type") == "scene_timing"]
    assert len(timing_rows) >= 1
    for row in timing_rows:
        assert row["run_time_sec"] > 0
        assert row["end_sec"] > row["start_sec"]
