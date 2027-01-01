"""Typed models for pipeline execution."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ExecutorType = Literal["shell", "python", "codex", "claude"]
StepStatus = Literal["pending", "running", "completed", "failed", "skipped"]


class StepSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    description: str = ""
    deps: list[str] = Field(default_factory=list)
    executor: ExecutorType = "shell"
    command: str | None = None
    prompt: str | None = None
    skill_paths: list[str] = Field(default_factory=list)
    agent_cli: str | None = None
    agent_model: str | None = None
    outputs: list[str] = Field(default_factory=list)
    validator_command: str | None = None
    retries: int = Field(default=0, ge=0)
    enabled: bool = True

    @model_validator(mode="after")
    def validate_execution_contract(self) -> StepSpec:
        # Disabled steps are allowed to omit execution fields.
        if not self.enabled:
            return self

        if self.executor in {"shell", "python"} and not self.command:
            raise ValueError(f"Step {self.id!r} requires `command` for executor={self.executor!r}")
        if self.executor in {"shell", "python"} and self.prompt:
            raise ValueError(
                f"Step {self.id!r} cannot define `prompt` for executor={self.executor!r}"
            )

        if self.executor in {"codex", "claude"} and not self.prompt:
            raise ValueError(f"Step {self.id!r} requires `prompt` for executor={self.executor!r}")
        if self.executor in {"codex", "claude"} and self.command:
            raise ValueError(
                f"Step {self.id!r} cannot define `command` "
                f"for executor={self.executor!r}; use `prompt`"
            )
        return self


class PipelineSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    variables: dict[str, str] = Field(default_factory=dict)
    steps: list[StepSpec]

    @model_validator(mode="after")
    def validate_graph(self) -> PipelineSpec:
        ids = [step.id for step in self.steps]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate step IDs are not allowed")

        known = set(ids)
        for step in self.steps:
            unknown = sorted(dep for dep in step.deps if dep not in known)
            if unknown:
                raise ValueError(f"Step {step.id!r} has unknown dependencies: {unknown}")
        return self
