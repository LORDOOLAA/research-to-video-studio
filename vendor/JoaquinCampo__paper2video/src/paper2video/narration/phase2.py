"""Phase-2 narration execution (deterministic, non-agentic)."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from paper2video.contracts.io import validate_artifact

from .benchmark_lib import (
    DEFAULT_SCRIPT_RECORD_TYPES,
    ModelConfig,
    load_model_configs,
    run_benchmark,
)


@dataclass(frozen=True)
class Phase2Result:
    stage_dir: Path
    canonical_timeline: Path
    selection_meta: Path


def select_model(models: list[ModelConfig], model_name: str) -> ModelConfig:
    for model in models:
        if model.name == model_name:
            return model
    available = ", ".join(model.name for model in models)
    raise ValueError(f"Requested model {model_name!r} not found. Available models: {available}")


def preflight_model_paths(model: ModelConfig, *, dry_run: bool) -> None:
    missing: list[str] = []
    for token in model.command:
        if not token.startswith("/"):
            continue
        if "{" in token or "}" in token:
            continue
        candidate = Path(token)
        if candidate.suffix == ".py" and not candidate.exists():
            missing.append(str(candidate))
            continue
        if not dry_run and candidate.suffix in {".onnx", ".bin"} and not candidate.exists():
            missing.append(str(candidate))
    if missing:
        raise ValueError(f"Missing model/runtime files: {missing}")


def parse_record_types(raw_types: str) -> set[str]:
    values = {item.strip() for item in raw_types.split(",") if item.strip()}
    if not values:
        return set(DEFAULT_SCRIPT_RECORD_TYPES)
    return values


def resolve_single_timeline_file(stage_dir: Path) -> Path:
    timeline_dir = stage_dir / "timelines"
    candidates = sorted(timeline_dir.glob("*-narration_timeline.jsonl"))
    if len(candidates) != 1:
        raise ValueError(
            f"Expected exactly one model timeline in {timeline_dir}, got {len(candidates)}"
        )
    return candidates[0]


def run_phase2_narration(
    *,
    script_path: Path,
    run_dir: Path,
    models_path: Path,
    model_name: str = "kokoro-v1-int8-af_heart",
    record_types: str = "chapter,segment,bridge,recap,outro",
    max_segments: int | None = None,
    dry_run: bool = False,
) -> Phase2Result:
    stage_dir = run_dir / "narration_stage"
    canonical_timeline = run_dir / "narration_timeline.jsonl"
    selection_meta = run_dir / "narration_selection.json"

    if not script_path.exists():
        raise ValueError(f"Script not found: {script_path}")
    if not models_path.exists():
        raise ValueError(f"Model config not found: {models_path}")

    validate_artifact(script_path, artifact_type="video_script")
    models = load_model_configs(models_path)
    selected_model = select_model(models, model_name)
    preflight_model_paths(selected_model, dry_run=dry_run)

    run = run_benchmark(
        script_path=script_path,
        output_dir=stage_dir,
        models=[selected_model],
        max_segments=max_segments,
        dry_run=dry_run,
        record_types=parse_record_types(record_types),
    )

    model_timeline = resolve_single_timeline_file(stage_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(model_timeline, canonical_timeline)
    validate_artifact(canonical_timeline, artifact_type="narration_timeline")

    meta = {
        "selected_model": selected_model.name,
        "models_config": str(models_path),
        "script": str(script_path),
        "stage_dir": str(stage_dir),
        "canonical_narration_timeline": str(canonical_timeline),
        "benchmark_summary": run["summary"],
    }
    selection_meta.write_text(
        json.dumps(meta, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    return Phase2Result(
        stage_dir=stage_dir,
        canonical_timeline=canonical_timeline,
        selection_meta=selection_meta,
    )
