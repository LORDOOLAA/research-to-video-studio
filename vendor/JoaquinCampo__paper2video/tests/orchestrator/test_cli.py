from __future__ import annotations

from pathlib import Path

import pytest

from paper2video.cli import parse_vars
from paper2video.orchestrator.config import load_pipeline_spec


def test_parse_vars_happy_path() -> None:
    parsed = parse_vars(["run_id=abc", "paper_url=https://arxiv.org/abs/2201.02177"])
    assert parsed["run_id"] == "abc"
    assert parsed["paper_url"] == "https://arxiv.org/abs/2201.02177"


def test_parse_vars_rejects_invalid() -> None:
    with pytest.raises(Exception):
        parse_vars(["invalid"])


def test_load_pipeline_spec(tmp_path: Path) -> None:
    path = tmp_path / "steps.yaml"
    path.write_text(
        "\n".join(
            [
                "steps:",
                "  - id: a",
                "    executor: shell",
                "    command: echo a",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    spec = load_pipeline_spec(path)
    assert [step.id for step in spec.steps] == ["a"]
