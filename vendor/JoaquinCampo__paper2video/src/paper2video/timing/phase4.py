"""Phase-4 scene timeline compile + sync QA/fix."""

from __future__ import annotations

import json
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from paper2video.contracts.io import (
    extract_video_id,
    iso_now_utc,
    read_jsonl,
    sanitize_id,
    validate_artifact,
    write_jsonl,
)


@dataclass(frozen=True)
class BeatRec:
    beat_id: str
    segment_id: str
    start_sec: float
    end_sec: float


@dataclass(frozen=True)
class Phase4Result:
    scene_timeline: Path
    scene_timeline_fixed: Path
    qa_report: Path
    qa_passed: bool
    qa_fixed_passed: bool
    warnings: list[str]


def _extract_beats(rows: list[dict[str, Any]]) -> list[BeatRec]:
    beats: list[BeatRec] = []
    for idx, row in enumerate(rows, start=1):
        if row.get("record_type") != "beat":
            continue
        beat_id = row.get("beat_id")
        segment_id = row.get("segment_id")
        start_sec = row.get("start_sec")
        end_sec = row.get("end_sec")
        if not isinstance(beat_id, str) or not beat_id:
            raise ValueError(f"narration beat {idx}: beat_id must be non-empty string")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"narration beat {idx}: segment_id must be non-empty string")
        if not isinstance(start_sec, int | float) or not isinstance(end_sec, int | float):
            raise ValueError(f"narration beat {idx}: start_sec/end_sec must be numeric")
        if float(end_sec) <= float(start_sec):
            raise ValueError(f"narration beat {idx}: end_sec must be > start_sec")
        beats.append(
            BeatRec(
                beat_id=beat_id,
                segment_id=segment_id,
                start_sec=float(start_sec),
                end_sec=float(end_sec),
            )
        )
    beats.sort(key=lambda item: item.start_sec)
    if not beats:
        raise ValueError("No beat rows found in narration timeline")
    return beats


def _segment_bounds_from_beats(beats: list[BeatRec]) -> dict[str, tuple[float, float]]:
    out: dict[str, tuple[float, float]] = {}
    grouped: dict[str, list[BeatRec]] = {}
    for beat in beats:
        grouped.setdefault(beat.segment_id, []).append(beat)
    for segment_id, values in grouped.items():
        values.sort(key=lambda item: item.start_sec)
        out[segment_id] = (values[0].start_sec, values[-1].end_sec)
    return out


def _load_template_library(path: Path | None) -> dict[str, dict[str, Any]]:
    if path is None:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Template library must be a JSON object")
    out: dict[str, dict[str, Any]] = {}
    for key, value in data.items():
        if isinstance(key, str) and isinstance(value, dict):
            out[key] = value
    return out


def _compile_scene_timeline_rows(
    *,
    narration_rows: list[dict[str, Any]],
    plan_rows: list[dict[str, Any]],
    source_narration_timeline: str,
    source_animation_plan: str,
    template_library: dict[str, dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str]]:
    beats = _extract_beats(narration_rows)
    beat_by_id = {beat.beat_id: beat for beat in beats}
    segment_bounds = _segment_bounds_from_beats(beats)
    video_id = extract_video_id(narration_rows, plan_rows)

    shots = [row for row in plan_rows if row.get("record_type") == "shot"]
    shots.sort(key=lambda row: int(row.get("order_index", 0)))
    if not shots:
        raise ValueError("animation_plan.jsonl has no shot rows")

    warnings: list[str] = []
    out: list[dict[str, Any]] = [
        {
            "record_type": "scene_timeline_meta",
            "video_id": video_id,
            "generated_at": iso_now_utc(),
            "source_narration_timeline": source_narration_timeline,
            "source_animation_plan": source_animation_plan,
        }
    ]

    for idx, shot in enumerate(shots, start=1):
        order_index = shot.get("order_index")
        shot_id = shot.get("shot_id")
        chapter_id = shot.get("chapter_id")
        segment_id = shot.get("segment_id")
        visual_template = shot.get("visual_template")
        visual_intent = shot.get("visual_intent")
        beat_start_id = shot.get("beat_start_id")
        beat_end_id = shot.get("beat_end_id")
        pre_roll = float(shot.get("pre_roll_sec", 0.0))
        post_roll = float(shot.get("post_roll_sec", 0.0))

        if not isinstance(order_index, int):
            raise ValueError(f"shot {idx}: order_index must be int")
        if not isinstance(shot_id, str) or not shot_id:
            raise ValueError(f"shot {idx}: shot_id must be non-empty string")
        if not isinstance(chapter_id, str) or not chapter_id:
            raise ValueError(f"shot {idx}: chapter_id must be non-empty string")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"shot {idx}: segment_id must be non-empty string")
        if not isinstance(visual_template, str) or not visual_template:
            raise ValueError(f"shot {idx}: visual_template must be non-empty string")
        if not isinstance(visual_intent, str) or not visual_intent:
            raise ValueError(f"shot {idx}: visual_intent must be non-empty string")

        if isinstance(beat_start_id, str) and isinstance(beat_end_id, str):
            start_beat = beat_by_id.get(beat_start_id)
            end_beat = beat_by_id.get(beat_end_id)
            if start_beat is None:
                raise ValueError(f"shot {shot_id}: beat_start_id not found")
            if end_beat is None:
                raise ValueError(f"shot {shot_id}: beat_end_id not found")
            start_sec = max(0.0, start_beat.start_sec - pre_roll)
            end_sec = end_beat.end_sec + post_roll
        else:
            bounds = segment_bounds.get(segment_id)
            if bounds is None:
                raise ValueError(f"shot {shot_id}: no beat range for segment {segment_id}")
            start_sec, end_sec = bounds

        if end_sec <= start_sec:
            raise ValueError(f"shot {shot_id}: end_sec must be > start_sec")
        run_time = end_sec - start_sec

        out.append(
            {
                "record_type": "scene_timing",
                "video_id": video_id,
                "order_index": order_index,
                "scene_id": f"scene-{sanitize_id(shot_id)}",
                "shot_id": shot_id,
                "chapter_id": chapter_id,
                "segment_id": segment_id,
                "start_sec": round(start_sec, 4),
                "end_sec": round(end_sec, 4),
                "run_time_sec": round(run_time, 4),
                "visual_template": visual_template,
                "visual_intent": visual_intent,
                "beat_start_id": beat_start_id if isinstance(beat_start_id, str) else None,
                "beat_end_id": beat_end_id if isinstance(beat_end_id, str) else None,
            }
        )

        template = template_library.get(visual_template, {})
        t_min = template.get("T_min")
        t_max = template.get("T_max")
        if isinstance(t_min, int | float) and run_time < float(t_min):
            warnings.append(
                f"{shot_id}: run_time {run_time:.3f}s below template T_min {float(t_min):.3f}s"
            )
        if isinstance(t_max, int | float) and run_time > float(t_max):
            warnings.append(
                f"{shot_id}: run_time {run_time:.3f}s above template T_max {float(t_max):.3f}s"
            )
    return out, warnings


def _run_sync_qa(
    scene_rows: list[dict[str, Any]],
    *,
    tolerance_sec: float,
) -> dict[str, Any]:
    scenes = [row for row in scene_rows if row.get("record_type") == "scene_timing"]
    scenes.sort(key=lambda row: int(row.get("order_index", 0)))

    mismatch_violations = 0
    overlap_violations = 0
    non_positive_violations = 0
    max_mismatch = 0.0

    prev_end: float | None = None
    for row in scenes:
        start_sec = float(row["start_sec"])
        end_sec = float(row["end_sec"])
        run_time_sec = float(row["run_time_sec"])
        implied = end_sec - start_sec
        if implied <= 0.0:
            non_positive_violations += 1
        mismatch = abs(run_time_sec - implied)
        max_mismatch = max(max_mismatch, mismatch)
        if mismatch > tolerance_sec:
            mismatch_violations += 1
        if prev_end is not None and start_sec < prev_end - tolerance_sec:
            overlap_violations += 1
        prev_end = end_sec

    return {
        "scene_count": len(scenes),
        "tolerance_sec": tolerance_sec,
        "scene_audio_mismatch_violations": mismatch_violations,
        "max_scene_audio_mismatch_sec": round(max_mismatch, 4),
        "overlap_violations": overlap_violations,
        "non_positive_duration_violations": non_positive_violations,
        "passed": mismatch_violations == 0
        and overlap_violations == 0
        and non_positive_violations == 0,
    }


def _auto_fix_scene_timeline(
    scene_rows: list[dict[str, Any]],
    *,
    tolerance_sec: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    fixed = deepcopy(scene_rows)
    fix_count = 0
    for row in fixed:
        if row.get("record_type") != "scene_timing":
            continue
        start_sec = float(row["start_sec"])
        end_sec = float(row["end_sec"])
        implied = round(end_sec - start_sec, 4)
        if implied <= 0.0:
            continue
        run_time_sec = float(row["run_time_sec"])
        mismatch = abs(run_time_sec - implied)
        if mismatch > tolerance_sec:
            row["run_time_sec"] = implied
            fix_count += 1
    return fixed, {"fix_count": fix_count, "tolerance_sec": tolerance_sec}


def run_phase4_scene_timeline(
    *,
    narration_timeline_path: Path,
    animation_plan_path: Path,
    run_dir: Path,
    qa_tolerance_sec: float = 0.12,
    auto_fix: bool = True,
    template_library_path: Path | None = None,
) -> Phase4Result:
    if not narration_timeline_path.exists():
        raise ValueError(f"Narration timeline not found: {narration_timeline_path}")
    if not animation_plan_path.exists():
        raise ValueError(f"Animation plan not found: {animation_plan_path}")
    if qa_tolerance_sec <= 0.0:
        raise ValueError("qa_tolerance_sec must be > 0")
    if template_library_path is not None and not template_library_path.exists():
        raise ValueError(f"Template library not found: {template_library_path}")

    validate_artifact(narration_timeline_path, artifact_type="narration_timeline")
    validate_artifact(animation_plan_path, artifact_type="animation_plan")

    narration_rows = read_jsonl(narration_timeline_path)
    plan_rows = read_jsonl(animation_plan_path)
    template_library = _load_template_library(template_library_path)
    scene_rows, warnings = _compile_scene_timeline_rows(
        narration_rows=narration_rows,
        plan_rows=plan_rows,
        source_narration_timeline=str(narration_timeline_path),
        source_animation_plan=str(animation_plan_path),
        template_library=template_library,
    )

    qa_before = _run_sync_qa(scene_rows, tolerance_sec=qa_tolerance_sec)
    if auto_fix:
        fixed_rows, fix_report = _auto_fix_scene_timeline(
            scene_rows,
            tolerance_sec=qa_tolerance_sec,
        )
    else:
        fixed_rows = scene_rows
        fix_report = {"fix_count": 0, "tolerance_sec": qa_tolerance_sec}
    qa_after = _run_sync_qa(fixed_rows, tolerance_sec=qa_tolerance_sec)

    status = "passed" if qa_after["passed"] else "failed"
    checks = {
        "scene_audio_sync": bool(qa_after["passed"]),
        "scene_overlap": qa_after["overlap_violations"] == 0,
        "durations_positive": qa_after["non_positive_duration_violations"] == 0,
        "warnings": warnings,
        "qa_before_fix": qa_before,
        "fix_report": fix_report,
        "qa_after_fix": qa_after,
    }
    failures: list[dict[str, Any]] = []
    if qa_after["scene_audio_mismatch_violations"] > 0:
        failures.append(
            {
                "check": "scene_audio_mismatch",
                "count": qa_after["scene_audio_mismatch_violations"],
            }
        )
    if qa_after["overlap_violations"] > 0:
        failures.append({"check": "overlap", "count": qa_after["overlap_violations"]})
    if qa_after["non_positive_duration_violations"] > 0:
        failures.append(
            {
                "check": "non_positive_duration",
                "count": qa_after["non_positive_duration_violations"],
            }
        )

    qa_report_payload = {
        "status": status,
        "sync_tolerance_sec": qa_tolerance_sec,
        "max_scene_audio_mismatch_sec": qa_after["max_scene_audio_mismatch_sec"],
        "checks": checks,
        "failures": failures,
    }

    run_dir.mkdir(parents=True, exist_ok=True)
    scene_timeline_path = run_dir / "scene_timeline.jsonl"
    scene_timeline_fixed_path = run_dir / "scene_timeline.fixed.jsonl"
    qa_report_path = run_dir / "qa_report.json"
    write_jsonl(scene_timeline_path, scene_rows)
    write_jsonl(scene_timeline_fixed_path, fixed_rows)
    qa_report_path.write_text(
        json.dumps(qa_report_payload, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )

    validate_artifact(scene_timeline_path, artifact_type="scene_timeline")
    validate_artifact(scene_timeline_fixed_path, artifact_type="scene_timeline")
    validate_artifact(qa_report_path, artifact_type="qa_report")

    return Phase4Result(
        scene_timeline=scene_timeline_path,
        scene_timeline_fixed=scene_timeline_fixed_path,
        qa_report=qa_report_path,
        qa_passed=bool(qa_before["passed"]),
        qa_fixed_passed=bool(qa_after["passed"]),
        warnings=warnings,
    )
