from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from paper2video.orchestrator.models import PipelineSpec
from paper2video.orchestrator.runner import (
    dependency_levels,
    run_pipeline,
    topological_order,
)


def test_topological_order_and_levels() -> None:
    spec = PipelineSpec.model_validate(
        {
            "steps": [
                {"id": "a", "executor": "shell", "command": "echo a"},
                {"id": "b", "executor": "shell", "command": "echo b", "deps": ["a"]},
                {"id": "c", "executor": "shell", "command": "echo c", "deps": ["a"]},
                {
                    "id": "d",
                    "executor": "shell",
                    "command": "echo d",
                    "deps": ["b", "c"],
                },
            ]
        }
    )
    assert topological_order(spec) == ["a", "b", "c", "d"]
    assert dependency_levels(spec) == [["a"], ["b", "c"], ["d"]]


def test_run_pipeline_parallel_and_logs(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    spec = PipelineSpec.model_validate(
        {
            "steps": [
                {
                    "id": "a",
                    "executor": "shell",
                    "command": "sleep 0.15; echo a > ${run_dir}/a.txt",
                    "outputs": ["${run_dir}/a.txt"],
                },
                {
                    "id": "b",
                    "executor": "shell",
                    "command": "sleep 0.15; echo b > ${run_dir}/b.txt",
                    "outputs": ["${run_dir}/b.txt"],
                },
                {
                    "id": "c",
                    "deps": ["a", "b"],
                    "executor": "shell",
                    "command": "echo c > ${run_dir}/c.txt",
                    "outputs": ["${run_dir}/c.txt"],
                },
            ]
        }
    )

    t0 = time.perf_counter()
    manifest = run_pipeline(
        spec=spec,
        run_dir=run_dir,
        paper_input="https://arxiv.org/abs/2201.02177",
        variables={},
        resume=False,
    )
    elapsed = time.perf_counter() - t0

    assert manifest.status == "completed"
    assert manifest.step_states["a"] == "completed"
    assert manifest.step_states["b"] == "completed"
    assert manifest.step_states["c"] == "completed"
    assert (run_dir / "logs" / "a.log").exists()
    assert (run_dir / "logs" / "b.log").exists()
    assert (run_dir / "logs" / "c.log").exists()
    assert elapsed < 0.32


def test_run_pipeline_failure_writes_manifest(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    spec = PipelineSpec.model_validate(
        {
            "steps": [
                {
                    "id": "bad",
                    "executor": "shell",
                    "command": "echo ok",
                    "outputs": ["${run_dir}/missing.txt"],
                }
            ]
        }
    )

    with pytest.raises(RuntimeError):
        run_pipeline(
            spec=spec,
            run_dir=run_dir,
            paper_input="https://arxiv.org/abs/2201.02177",
            variables={},
            resume=False,
        )

    manifest = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "failed"
    assert manifest["failed_step"] == "bad"
    assert manifest["step_states"]["bad"] == "failed"


def test_run_pipeline_resume_skips_completed_steps(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    spec_fail = PipelineSpec.model_validate(
        {
            "steps": [
                {
                    "id": "s1",
                    "executor": "shell",
                    "command": "echo ran >> ${run_dir}/counter.txt; touch ${run_dir}/s1.txt",
                    "outputs": ["${run_dir}/s1.txt"],
                },
                {
                    "id": "s2",
                    "deps": ["s1"],
                    "executor": "shell",
                    "command": "echo still-failing",
                    "outputs": ["${run_dir}/s2.txt"],
                },
            ]
        }
    )
    with pytest.raises(RuntimeError):
        run_pipeline(
            spec=spec_fail,
            run_dir=run_dir,
            paper_input="https://arxiv.org/abs/2201.02177",
            variables={},
            resume=False,
        )

    spec_resume = PipelineSpec.model_validate(
        {
            "steps": [
                {
                    "id": "s1",
                    "executor": "shell",
                    "command": "echo ran >> ${run_dir}/counter.txt; touch ${run_dir}/s1.txt",
                    "outputs": ["${run_dir}/s1.txt"],
                },
                {
                    "id": "s2",
                    "deps": ["s1"],
                    "executor": "shell",
                    "command": "touch ${run_dir}/s2.txt",
                    "outputs": ["${run_dir}/s2.txt"],
                },
            ]
        }
    )
    manifest = run_pipeline(
        spec=spec_resume,
        run_dir=run_dir,
        paper_input="https://arxiv.org/abs/2201.02177",
        variables={},
        resume=True,
    )
    assert manifest.status == "completed"
    lines = (run_dir / "counter.txt").read_text(encoding="utf-8").splitlines()
    assert lines == ["ran"]


def test_run_pipeline_injects_paper_input_template_variable(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    spec = PipelineSpec.model_validate(
        {
            "steps": [
                {
                    "id": "paper",
                    "executor": "shell",
                    "command": "echo ${paper_input} > ${run_dir}/paper.txt",
                    "outputs": ["${run_dir}/paper.txt"],
                }
            ]
        }
    )
    paper_input = "https://arxiv.org/abs/2201.02177"
    manifest = run_pipeline(
        spec=spec,
        run_dir=run_dir,
        paper_input=paper_input,
        variables={},
        resume=False,
    )
    assert manifest.status == "completed"
    assert (run_dir / "paper.txt").read_text(encoding="utf-8").strip() == paper_input
