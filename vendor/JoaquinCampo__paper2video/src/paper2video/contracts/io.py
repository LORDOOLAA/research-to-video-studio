"""JSON/JSONL IO and contract validation helpers."""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ValidationError

from .models import (
    QaReport,
    RunManifest,
    rethrow_as_value_error,
    validate_animation_plan_rows,
    validate_animation_review_rows,
    validate_animation_spec_rows,
    validate_continuity_timeline_rows,
    validate_narration_timeline_rows,
    validate_scene_timeline_rows,
    validate_video_script_rows,
)

ArtifactType = Literal[
    "video_script",
    "narration_timeline",
    "continuity_timeline",
    "animation_spec",
    "animation_review",
    "animation_plan",
    "scene_timeline",
    "qa_report",
    "run_manifest",
]

SCRIPT_RECORD_TYPES = {"chapter", "segment", "bridge", "recap", "outro"}


def sanitize_id(value: str) -> str:
    """Collapse non-alphanumeric runs into hyphens, strip leading/trailing hyphens."""
    token = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-")
    return token or "item"


def extract_video_id(*row_groups: list[dict[str, Any]]) -> str:
    """Return the first non-empty video_id found across row groups."""
    for rows in row_groups:
        for row in rows:
            if row.get("record_type") == "video_meta":
                value = row.get("video_id")
                if isinstance(value, str) and value:
                    return value
            value = row.get("video_id")
            if isinstance(value, str) and value:
                return value
    return "unknown-video-id"


def iso_now_utc() -> str:
    """Return current UTC timestamp in compact ISO-8601 format."""
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        data = json.loads(line)
        if not isinstance(data, dict):
            raise ValueError(f"{path}:{line_no} must be a JSON object")
        rows.append(data)
    return rows


def write_jsonl(path: Path, records: Iterable[dict[str, Any] | BaseModel]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for record in records:
        if isinstance(record, BaseModel):
            payload = record.model_dump(mode="json", by_alias=True)
        else:
            payload = record
        lines.append(json.dumps(payload, ensure_ascii=True))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def validate_artifact(path: Path, artifact_type: ArtifactType) -> Any:
    if artifact_type == "video_script":
        return validate_video_script_rows(read_jsonl(path))
    if artifact_type == "narration_timeline":
        return validate_narration_timeline_rows(read_jsonl(path))
    if artifact_type == "continuity_timeline":
        return validate_continuity_timeline_rows(read_jsonl(path))
    if artifact_type == "animation_spec":
        return validate_animation_spec_rows(read_jsonl(path))
    if artifact_type == "animation_review":
        return validate_animation_review_rows(read_jsonl(path))
    if artifact_type == "animation_plan":
        return validate_animation_plan_rows(read_jsonl(path))
    if artifact_type == "scene_timeline":
        return validate_scene_timeline_rows(read_jsonl(path))
    if artifact_type == "qa_report":
        try:
            return QaReport.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except ValidationError as exc:
            rethrow_as_value_error(exc)
    if artifact_type == "run_manifest":
        try:
            return RunManifest.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except ValidationError as exc:
            rethrow_as_value_error(exc)
    raise ValueError(f"Unsupported artifact_type: {artifact_type}")
