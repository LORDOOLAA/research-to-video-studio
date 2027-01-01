"""Configuration loading for pipeline specs."""

from __future__ import annotations

from pathlib import Path

import yaml  # type: ignore[import-untyped]

from .models import PipelineSpec


def load_pipeline_spec(path: Path) -> PipelineSpec:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"Invalid pipeline spec file: {path}")
    return PipelineSpec.model_validate(raw)
