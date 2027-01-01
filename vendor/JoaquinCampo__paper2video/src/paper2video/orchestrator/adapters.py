"""Executor adapters for pipeline steps."""

from __future__ import annotations

import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .models import StepSpec


@dataclass(frozen=True)
class RunContext:
    cwd: Path


@dataclass(frozen=True)
class StepRunResult:
    return_code: int
    stdout: str
    stderr: str
    command_display: str


class ShellAdapter:
    def run(
        self,
        *,
        step: StepSpec,
        command: str | None,
        prompt: str | None,
        skill_paths: list[str],
        context: RunContext,
    ) -> StepRunResult:
        del prompt, skill_paths
        if not command:
            raise RuntimeError(f"Step {step.id!r} has no command for shell execution")
        proc = subprocess.run(
            command,
            shell=True,
            cwd=context.cwd,
            text=True,
            capture_output=True,
            check=False,
        )
        return StepRunResult(
            return_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            command_display=command,
        )


class CodexAdapter(ShellAdapter):
    @staticmethod
    def _build_prompt(prompt: str, skill_paths: list[str]) -> str:
        if not skill_paths:
            return prompt
        lines = [
            prompt.rstrip(),
            "",
            "Apply these skill files before executing the task:",
            *[f"- {path}" for path in skill_paths],
        ]
        return "\n".join(lines)

    def run(
        self,
        *,
        step: StepSpec,
        command: str | None,
        prompt: str | None,
        skill_paths: list[str],
        context: RunContext,
    ) -> StepRunResult:
        if command:
            raise RuntimeError(
                f"Step {step.id!r} uses executor='codex' and must use `prompt`, not `command`"
            )
        if not prompt:
            raise RuntimeError(f"Step {step.id!r} missing prompt for codex execution")

        cli = step.agent_cli or "codex"
        built_prompt = self._build_prompt(prompt, skill_paths)
        argv = [cli, "exec", "--skip-git-repo-check", built_prompt]
        if step.agent_model:
            argv.extend(["--model", step.agent_model])

        proc = subprocess.run(
            argv,
            cwd=context.cwd,
            text=True,
            capture_output=True,
            check=False,
        )
        return StepRunResult(
            return_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            command_display=" ".join(shlex.quote(token) for token in argv),
        )


class ClaudeAdapter(ShellAdapter):
    @staticmethod
    def _build_prompt(prompt: str, skill_paths: list[str]) -> str:
        if not skill_paths:
            return prompt
        lines = [
            prompt.rstrip(),
            "",
            "Apply these skill files before executing the task:",
            *[f"- {path}" for path in skill_paths],
        ]
        return "\n".join(lines)

    def run(
        self,
        *,
        step: StepSpec,
        command: str | None,
        prompt: str | None,
        skill_paths: list[str],
        context: RunContext,
    ) -> StepRunResult:
        if command:
            raise RuntimeError(
                f"Step {step.id!r} uses executor='claude' and must use `prompt`, not `command`"
            )
        if not prompt:
            raise RuntimeError(f"Step {step.id!r} missing prompt for claude execution")

        cli = step.agent_cli or "claude"
        built_prompt = self._build_prompt(prompt, skill_paths)
        argv = [cli, "-p", built_prompt]
        if step.agent_model:
            argv.extend(["--model", step.agent_model])

        proc = subprocess.run(
            argv,
            cwd=context.cwd,
            text=True,
            capture_output=True,
            check=False,
        )
        return StepRunResult(
            return_code=proc.returncode,
            stdout=proc.stdout,
            stderr=proc.stderr,
            command_display=" ".join(shlex.quote(token) for token in argv),
        )


def get_adapter(executor: str) -> ShellAdapter:
    if executor in {"shell", "python"}:
        return ShellAdapter()
    if executor == "codex":
        return CodexAdapter()
    if executor == "claude":
        return ClaudeAdapter()
    raise ValueError(f"Unsupported executor: {executor}")
