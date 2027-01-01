from __future__ import annotations

import pytest
from pydantic import ValidationError

from paper2video.orchestrator.models import PipelineSpec, StepSpec


def test_shell_step_requires_command() -> None:
    with pytest.raises(ValidationError):
        StepSpec(id="s1", executor="shell")


def test_shell_step_rejects_prompt() -> None:
    with pytest.raises(ValidationError):
        StepSpec(id="s1", executor="shell", command="echo hi", prompt="do something")


def test_codex_step_requires_prompt_and_rejects_command() -> None:
    with pytest.raises(ValidationError):
        StepSpec(id="a1", executor="codex")

    with pytest.raises(ValidationError):
        StepSpec(id="a2", executor="codex", command="echo nope", prompt="agent task")

    step = StepSpec(id="a3", executor="codex", prompt="agent task")
    assert step.prompt == "agent task"


def test_disabled_step_can_omit_execution_fields() -> None:
    step = StepSpec(id="future", executor="python", enabled=False)
    assert step.enabled is False


def test_pipeline_dependency_validation_still_applies() -> None:
    with pytest.raises(ValidationError):
        PipelineSpec.model_validate(
            {
                "steps": [
                    {"id": "a", "executor": "shell", "command": "echo a"},
                    {
                        "id": "b",
                        "deps": ["missing"],
                        "executor": "shell",
                        "command": "echo b",
                    },
                ]
            }
        )
