"""Dependency-aware pipeline runner with run manifest updates."""

from __future__ import annotations

import json
import subprocess
import time
from collections import defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from string import Template
from typing import Any

from paper2video.contracts.models import RunManifest

from .adapters import RunContext, get_adapter
from .models import PipelineSpec, StepSpec


def _utc_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _step_map(spec: PipelineSpec) -> dict[str, StepSpec]:
    return {step.id: step for step in spec.steps}


def topological_order(spec: PipelineSpec) -> list[str]:
    step_ids = [step.id for step in spec.steps]
    indegree = {step.id: len(step.deps) for step in spec.steps}
    edges: dict[str, list[str]] = defaultdict(list)
    for step in spec.steps:
        for dep in step.deps:
            edges[dep].append(step.id)

    queue = deque([sid for sid in step_ids if indegree[sid] == 0])
    out: list[str] = []
    while queue:
        sid = queue.popleft()
        out.append(sid)
        for nxt in edges.get(sid, []):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)

    if len(out) != len(spec.steps):
        unresolved = [sid for sid, deg in indegree.items() if deg > 0]
        raise ValueError(f"Cycle detected in pipeline steps: {unresolved}")

    order_index = {sid: idx for idx, sid in enumerate(step_ids)}
    out.sort(key=lambda sid: order_index[sid])

    indegree = {step.id: len(step.deps) for step in spec.steps}
    ready = [sid for sid in step_ids if indegree[sid] == 0]
    ordered: list[str] = []
    while ready:
        sid = ready.pop(0)
        ordered.append(sid)
        for nxt in edges.get(sid, []):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
        ready.sort(key=lambda x: order_index[x])
    return ordered


def dependency_levels(spec: PipelineSpec) -> list[list[str]]:
    order_index = {step.id: idx for idx, step in enumerate(spec.steps)}
    indegree = {step.id: len(step.deps) for step in spec.steps}
    edges: dict[str, list[str]] = defaultdict(list)
    for step in spec.steps:
        for dep in step.deps:
            edges[dep].append(step.id)

    current = sorted(
        [sid for sid, deg in indegree.items() if deg == 0],
        key=lambda sid: order_index[sid],
    )
    levels: list[list[str]] = []
    consumed = 0
    while current:
        levels.append(current)
        consumed += len(current)
        next_nodes: list[str] = []
        for sid in current:
            for nxt in edges.get(sid, []):
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    next_nodes.append(nxt)
        current = sorted(next_nodes, key=lambda sid: order_index[sid])

    if consumed != len(spec.steps):
        unresolved = [sid for sid, deg in indegree.items() if deg > 0]
        raise ValueError(f"Cycle detected in pipeline steps: {unresolved}")
    return levels


def render_template(text: str, variables: dict[str, str]) -> str:
    try:
        return Template(text).substitute(variables)
    except KeyError as exc:
        raise ValueError(f"Missing template variable: {exc.args[0]}") from exc


def _resolve_step_templates(
    step: StepSpec,
    variables: dict[str, str],
) -> tuple[str | None, str | None, list[str], str | None, list[str]]:
    command = render_template(step.command, variables) if step.command else None
    prompt = render_template(step.prompt, variables) if step.prompt else None
    skill_paths = [render_template(path, variables) for path in step.skill_paths]
    validator_command = (
        render_template(step.validator_command, variables) if step.validator_command else None
    )
    output_paths = [render_template(path, variables) for path in step.outputs]
    return command, prompt, skill_paths, validator_command, output_paths


def _validate_outputs(step: StepSpec, output_paths: list[str]) -> None:
    missing = [path for path in output_paths if not Path(path).exists()]
    if missing:
        raise RuntimeError(f"Step {step.id!r} missing required outputs: {missing}")


def _run_validator(step: StepSpec, command: str, context: RunContext) -> None:
    proc = subprocess.run(
        command,
        shell=True,
        cwd=context.cwd,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Validator failed for step {step.id!r} ({proc.returncode})\n"
            f"command: {command}\n"
            f"stdout:\n{proc.stdout}\n"
            f"stderr:\n{proc.stderr}"
        )


def _append_step_log(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(content)


def _execute_step(
    *,
    step: StepSpec,
    all_vars: dict[str, str],
    context: RunContext,
    log_path: Path,
) -> tuple[dict[str, Any], list[str]]:
    command, prompt, skill_paths, validator_command, output_paths = _resolve_step_templates(
        step, all_vars
    )
    attempts = step.retries + 1
    last_error: Exception | None = None
    last_metric: dict[str, Any] = {}

    for attempt in range(1, attempts + 1):
        started_at = _utc_now()
        t0 = time.perf_counter()
        try:
            adapter = get_adapter(step.executor)
            result = adapter.run(
                step=step,
                command=command,
                prompt=prompt,
                skill_paths=skill_paths,
                context=context,
            )
            _append_step_log(
                log_path,
                (
                    f"\n=== ATTEMPT {attempt} ===\n"
                    f"started_at: {started_at}\n"
                    f"executor: {step.executor}\n"
                    f"command: {result.command_display}\n"
                    f"return_code: {result.return_code}\n\n"
                    f"[stdout]\n{result.stdout}\n"
                    f"[stderr]\n{result.stderr}\n"
                ),
            )
            if result.return_code != 0:
                raise RuntimeError(f"Step {step.id!r} failed ({result.return_code})")

            _validate_outputs(step, output_paths)
            if validator_command:
                _run_validator(step, validator_command, context)

            ended_at = _utc_now()
            duration = round(time.perf_counter() - t0, 6)
            metric = {
                "status": "completed",
                "attempt": attempt,
                "start_ts": started_at,
                "end_ts": ended_at,
                "duration_sec": duration,
                "executor": step.executor,
                "log_path": str(log_path),
                "command": result.command_display,
            }
            return metric, output_paths
        except Exception as exc:  # noqa: BLE001
            ended_at = _utc_now()
            duration = round(time.perf_counter() - t0, 6)
            last_error = exc
            last_metric = {
                "status": "failed",
                "attempt": attempt,
                "start_ts": started_at,
                "end_ts": ended_at,
                "duration_sec": duration,
                "executor": step.executor,
                "log_path": str(log_path),
                "error": str(exc),
            }
            _append_step_log(
                log_path,
                (f"\n=== ATTEMPT {attempt} FAILED ===\nstarted_at: {started_at}\nerror: {exc}\n"),
            )
            if attempt == attempts:
                break

    if last_error is None:
        raise RuntimeError(f"Step {step.id!r} failed for unknown reason")
    raise RuntimeError(json.dumps(last_metric)) from last_error


def _dump_manifest(path: Path, manifest: RunManifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = manifest.model_dump(mode="json", by_alias=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _extract_selected_steps(
    order: list[str],
    *,
    from_step: str | None,
    to_step: str | None,
) -> list[str]:
    selected = order
    if from_step:
        selected = selected[selected.index(from_step) :]
    if to_step:
        selected = selected[: selected.index(to_step) + 1]
    return selected


def run_pipeline(
    *,
    spec: PipelineSpec,
    run_dir: Path,
    paper_input: str,
    variables: dict[str, str],
    from_step: str | None = None,
    to_step: str | None = None,
    resume: bool = True,
    cwd: Path | None = None,
) -> RunManifest:
    run_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = run_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    context = RunContext(cwd=cwd or Path.cwd())
    manifest_path = run_dir / "run_manifest.json"
    steps_by_id = _step_map(spec)
    order = topological_order(spec)
    levels = dependency_levels(spec)

    if from_step and from_step not in steps_by_id:
        raise ValueError(f"Unknown from_step: {from_step}")
    if to_step and to_step not in steps_by_id:
        raise ValueError(f"Unknown to_step: {to_step}")

    selected = _extract_selected_steps(order, from_step=from_step, to_step=to_step)
    selected_set = set(selected)
    all_vars = {
        **spec.variables,
        **variables,
        "run_dir": str(run_dir),
        "paper_input": paper_input,
    }
    run_id = all_vars.get("run_id", run_dir.name)

    started_at = _utc_now()
    step_states: dict[str, str] = {sid: "pending" for sid in selected}
    step_metrics: dict[str, dict[str, Any]] = {}
    artifacts: dict[str, str] = {}

    if resume and manifest_path.exists():
        previous = RunManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
        started_at = previous.started_at
        artifacts.update(previous.artifacts)
        step_metrics.update(previous.step_metrics)
        for sid in selected:
            prior = previous.step_states.get(sid, "pending")
            if prior in {"completed", "skipped"}:
                step_states[sid] = prior
            else:
                step_states[sid] = "pending"

    def persist(status: str, failed_step: str | None = None) -> RunManifest:
        manifest = RunManifest(
            run_id=run_id,
            paper_input=paper_input,
            started_at=started_at,
            finished_at="" if status == "running" else _utc_now(),
            status=status,  # type: ignore[arg-type]
            failed_step=failed_step,
            step_states=step_states,  # type: ignore[arg-type]
            step_metrics=step_metrics,
            artifacts=artifacts,
            logs_dir=str(logs_dir),
        )
        _dump_manifest(manifest_path, manifest)
        return manifest

    persist("running")

    for level in levels:
        level_ids = [sid for sid in level if sid in selected_set]
        if not level_ids:
            continue

        runnable: list[str] = []
        for sid in level_ids:
            step = steps_by_id[sid]
            if step_states[sid] in {"completed", "skipped"}:
                continue
            if not step.enabled:
                step_states[sid] = "skipped"
                step_metrics[sid] = {
                    "status": "skipped",
                    "start_ts": _utc_now(),
                    "end_ts": _utc_now(),
                    "duration_sec": 0.0,
                }
                persist("running")
                continue
            runnable.append(sid)

        if not runnable:
            continue

        for sid in runnable:
            step_states[sid] = "running"
            step_metrics[sid] = {
                "status": "running",
                "start_ts": _utc_now(),
                "log_path": str(logs_dir / f"{sid}.log"),
            }
        persist("running")

        failures: dict[str, str] = {}
        with ThreadPoolExecutor(max_workers=len(runnable)) as executor:
            futures = {
                executor.submit(
                    _execute_step,
                    step=steps_by_id[sid],
                    all_vars=all_vars,
                    context=context,
                    log_path=logs_dir / f"{sid}.log",
                ): sid
                for sid in runnable
            }

            for future in as_completed(futures):
                sid = futures[future]
                try:
                    metric, output_paths = future.result()
                    step_states[sid] = "completed"
                    step_metrics[sid] = metric
                    for idx, output_path in enumerate(output_paths, start=1):
                        key = f"{sid}.{idx}"
                        artifacts[key] = output_path
                except Exception as exc:  # noqa: BLE001
                    failures[sid] = str(exc)
                    step_states[sid] = "failed"
                    step_metrics[sid] = {
                        **step_metrics.get(sid, {}),
                        "status": "failed",
                        "end_ts": _utc_now(),
                        "error": str(exc),
                    }
                persist("running")

        if failures:
            failed_sid = next(sid for sid in level_ids if sid in failures)
            persist("failed", failed_step=failed_sid)
            raise RuntimeError(f"Pipeline failed at step {failed_sid!r}: {failures[failed_sid]}")

    return persist("completed")
