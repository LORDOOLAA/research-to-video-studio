#!/usr/bin/env python3
"""Local TTS benchmark tooling for video_script.jsonl narration segments."""

from __future__ import annotations

import json
import math
import os
import re
import statistics
import subprocess
import time
import wave
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from paper2video.contracts.io import (
    SCRIPT_RECORD_TYPES as DEFAULT_SCRIPT_RECORD_TYPES,
)
from paper2video.contracts.io import (
    iso_now_utc,
    read_jsonl,
    write_jsonl,
)

ALLOWED_TEXT_VIA = {"arg", "stdin", "none"}


@dataclass(frozen=True)
class Segment:
    order_index: int
    chapter_id: str
    segment_id: str
    narration_text: str
    record_type: str


@dataclass(frozen=True)
class ModelConfig:
    name: str
    command: list[str]
    text_via: str
    timeout_sec: float = 120.0
    description: str = ""
    vars: dict[str, str] | None = None
    env: dict[str, str] | None = None


def extract_script_segments(
    rows: list[dict[str, Any]],
    record_types: set[str] | None = None,
    max_segments: int | None = None,
) -> list[Segment]:
    selected_types = record_types or DEFAULT_SCRIPT_RECORD_TYPES
    segments: list[Segment] = []
    for idx, row in enumerate(rows, start=1):
        rtype = row.get("record_type")
        if rtype not in selected_types:
            continue

        order_index = row.get("order_index")
        chapter_id = row.get("chapter_id")
        segment_id = row.get("segment_id")
        narration_text = row.get("narration_text")
        if not isinstance(order_index, int):
            raise ValueError(f"record {idx}: order_index must be integer")
        if not isinstance(chapter_id, str) or not chapter_id:
            raise ValueError(f"record {idx}: chapter_id must be non-empty string")
        if not isinstance(segment_id, str) or not segment_id:
            raise ValueError(f"record {idx}: segment_id must be non-empty string")
        if not isinstance(narration_text, str) or not narration_text.strip():
            raise ValueError(f"record {idx}: narration_text must be non-empty string")
        segments.append(
            Segment(
                order_index=order_index,
                chapter_id=chapter_id,
                segment_id=segment_id,
                narration_text=narration_text.strip(),
                record_type=rtype,
            )
        )

    if not segments:
        raise ValueError(
            "No narration records found in video_script.jsonl for selected record types"
        )

    segments.sort(key=lambda s: s.order_index)
    if max_segments is not None:
        if max_segments <= 0:
            raise ValueError("max_segments must be > 0 when provided")
        segments = segments[:max_segments]
    return segments


def _guess_text_via(command: list[str]) -> str:
    has_text_placeholder = any("{text}" in token for token in command)
    return "arg" if has_text_placeholder else "stdin"


def load_model_configs(config_path: Path) -> list[ModelConfig]:
    data = json.loads(config_path.read_text(encoding="utf-8"))
    models_data: Any
    if isinstance(data, list):
        models_data = data
    elif isinstance(data, dict):
        models_data = data.get("models")
    else:
        raise ValueError("Model config must be a JSON object with `models` or a JSON array")

    if not isinstance(models_data, list) or not models_data:
        raise ValueError("Model config must include a non-empty `models` list")

    models: list[ModelConfig] = []
    for idx, item in enumerate(models_data, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"models[{idx}] must be an object")
        name = item.get("name")
        command = item.get("command")
        text_via = item.get("text_via")
        timeout_sec = item.get("timeout_sec", 120.0)
        description = item.get("description", "")
        model_vars = item.get("vars")
        model_env = item.get("env")

        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"models[{idx}].name must be a non-empty string")
        if (
            not isinstance(command, list)
            or not command
            or not all(isinstance(t, str) and t for t in command)
        ):
            raise ValueError(f"models[{idx}].command must be a non-empty list of non-empty strings")

        if text_via is None:
            text_via = _guess_text_via(command)
        if text_via not in ALLOWED_TEXT_VIA:
            raise ValueError(
                f"models[{idx}].text_via must be one of "
                f"{sorted(ALLOWED_TEXT_VIA)}; got {text_via!r}"
            )

        has_text_placeholder = any("{text}" in token for token in command)
        if text_via == "arg" and not has_text_placeholder:
            raise ValueError(
                f"models[{idx}] uses text_via='arg' but command has no {{text}} placeholder"
            )
        if text_via == "stdin" and has_text_placeholder:
            raise ValueError(
                f"models[{idx}] uses text_via='stdin' but command includes {{text}} placeholder"
            )
        if not isinstance(timeout_sec, int | float) or timeout_sec <= 0:
            raise ValueError(f"models[{idx}].timeout_sec must be > 0")

        if model_vars is not None:
            if not isinstance(model_vars, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in model_vars.items()
            ):
                raise ValueError(
                    f"models[{idx}].vars must be an object<string, string> if provided"
                )
        if model_env is not None:
            if not isinstance(model_env, dict) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in model_env.items()
            ):
                raise ValueError(f"models[{idx}].env must be an object<string, string> if provided")

        models.append(
            ModelConfig(
                name=name.strip(),
                command=command,
                text_via=text_via,
                timeout_sec=float(timeout_sec),
                description=description if isinstance(description, str) else "",
                vars=model_vars,
                env=model_env,
            )
        )
    return models


def build_command(model: ModelConfig, text: str, output_wav: Path) -> list[str]:
    params = {"text": text, "output_wav": str(output_wav)}
    if model.vars:
        params.update(model.vars)

    rendered: list[str] = []
    for token in model.command:
        try:
            rendered.append(token.format_map(params))
        except KeyError as exc:
            missing = exc.args[0]
            raise KeyError(
                f"Model {model.name!r} command references unknown placeholder {{{missing}}}"
            ) from exc
    return rendered


def wav_duration_sec(path: Path) -> float:
    with wave.open(str(path), "rb") as wav_f:
        frames = wav_f.getnframes()
        rate = wav_f.getframerate()
    if rate <= 0:
        raise ValueError(f"Invalid WAV file with non-positive sample rate: {path}")
    return frames / float(rate)


def _sanitize_segment_token(text: str) -> str:
    token = re.sub(r"[^A-Za-z0-9._-]+", "-", text)
    token = re.sub(r"-{2,}", "-", token).strip("-")
    return token or "segment"


def _truncate(text: str, max_len: int = 500) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."


def _to_text(value: str | bytes | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def run_single_segment(
    model: ModelConfig,
    segment: Segment,
    model_output_dir: Path,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    safe_seg = _sanitize_segment_token(segment.segment_id)
    output_wav = model_output_dir / f"{segment.order_index:05d}-{safe_seg}.wav"
    command = build_command(model=model, text=segment.narration_text, output_wav=output_wav)

    base_record: dict[str, Any] = {
        "record_type": "benchmark_result",
        "generated_at": iso_now_utc(),
        "model_name": model.name,
        "order_index": segment.order_index,
        "record_subtype": segment.record_type,
        "chapter_id": segment.chapter_id,
        "segment_id": segment.segment_id,
        "narration_chars": len(segment.narration_text),
        "narration_words": len(segment.narration_text.split()),
        "command": command,
        "output_wav": str(output_wav),
        "dry_run": dry_run,
    }
    if dry_run:
        base_record.update(
            {
                "success": True,
                "return_code": 0,
                "runtime_sec": 0.0,
                "audio_duration_sec": None,
                "real_time_factor": None,
                "stdout_excerpt": "",
                "stderr_excerpt": "",
            }
        )
        return base_record

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    stdin_text = segment.narration_text if model.text_via == "stdin" else None
    env = os.environ.copy()
    if model.env:
        env.update(model.env)

    start = time.perf_counter()
    try:
        proc = subprocess.run(
            command,
            input=stdin_text,
            text=True,
            capture_output=True,
            timeout=model.timeout_sec,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        runtime = time.perf_counter() - start
        timeout_stdout = _to_text(exc.stdout)
        timeout_stderr = _to_text(exc.stderr)
        base_record.update(
            {
                "success": False,
                "return_code": None,
                "runtime_sec": round(runtime, 4),
                "audio_duration_sec": None,
                "real_time_factor": None,
                "stdout_excerpt": _truncate(timeout_stdout),
                "stderr_excerpt": _truncate(f"{timeout_stderr}\nTIMEOUT"),
            }
        )
        return base_record

    runtime = time.perf_counter() - start
    audio_duration = None
    success = proc.returncode == 0 and output_wav.exists()
    if success:
        try:
            audio_duration = wav_duration_sec(output_wav)
        except Exception as exc:  # pragma: no cover - defensive parse error handling
            success = False
            audio_duration = None
            proc_stderr = f"{proc.stderr}\nWAV_PARSE_ERROR: {exc}"
        else:
            proc_stderr = proc.stderr
    else:
        proc_stderr = proc.stderr

    rtf = None
    if audio_duration and audio_duration > 0:
        rtf = runtime / audio_duration

    base_record.update(
        {
            "success": bool(success),
            "return_code": proc.returncode,
            "runtime_sec": round(runtime, 4),
            "audio_duration_sec": round(audio_duration, 4) if audio_duration is not None else None,
            "real_time_factor": round(rtf, 4) if rtf is not None and math.isfinite(rtf) else None,
            "stdout_excerpt": _truncate(proc.stdout or ""),
            "stderr_excerpt": _truncate(proc_stderr or ""),
        }
    )
    return base_record


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return float(statistics.fmean(values))


def summarize_model_results(model_name: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    success_rows = [row for row in rows if row.get("success")]
    rtf_values = [
        float(row["real_time_factor"])
        for row in success_rows
        if isinstance(row.get("real_time_factor"), int | float)
    ]
    duration_values = [
        float(row["audio_duration_sec"])
        for row in success_rows
        if isinstance(row.get("audio_duration_sec"), int | float)
    ]
    runtime_values = [
        float(row["runtime_sec"]) for row in rows if isinstance(row.get("runtime_sec"), int | float)
    ]
    avg_rtf = _mean(rtf_values)
    avg_duration = _mean(duration_values)
    return {
        "model_name": model_name,
        "success_count": len(success_rows),
        "failure_count": len(rows) - len(success_rows),
        "avg_real_time_factor": round(avg_rtf, 4) if avg_rtf is not None else None,
        "avg_audio_duration_sec": round(avg_duration, 4) if avg_duration is not None else None,
        "total_runtime_sec": round(sum(runtime_values), 4),
    }


def write_segment_level_timeline(
    *,
    video_id: str,
    model_name: str,
    rows: list[dict[str, Any]],
    output_path: Path,
) -> None:
    sorted_rows = sorted(rows, key=lambda row: row["order_index"])
    now = iso_now_utc()
    out_rows: list[dict[str, Any]] = [
        {
            "record_type": "timeline_meta",
            "video_id": video_id,
            "generator": "tts_benchmark",
            "generated_at": now,
            "model_name": model_name,
            "granularity": "segment",
        }
    ]
    cursor = 0.0
    beat_num = 0
    for row in sorted_rows:
        if not row.get("success"):
            continue
        dur = row.get("audio_duration_sec")
        if not isinstance(dur, int | float) or dur <= 0:
            continue
        beat_num += 1
        start_sec = round(cursor, 4)
        end_sec = round(cursor + float(dur), 4)
        cursor = end_sec
        out_rows.append(
            {
                "record_type": "beat",
                "video_id": video_id,
                "segment_id": row["segment_id"],
                "beat_id": f"seg-beat-{beat_num:04d}",
                "start_sec": start_sec,
                "end_sec": end_sec,
                "text": f"SEGMENT[{row['segment_id']}]",
                "kind": "marker",
            }
        )
    write_jsonl(output_path, out_rows)


def write_summary_markdown(
    *,
    output_path: Path,
    run_summary: dict[str, Any],
    model_summaries: list[dict[str, Any]],
) -> None:
    lines: list[str] = []
    lines.append("# Local TTS Benchmark Summary")
    lines.append("")
    lines.append(f"- generated_at: {run_summary['generated_at']}")
    lines.append(f"- video_id: {run_summary['video_id']}")
    lines.append(f"- total_models: {run_summary['total_models']}")
    lines.append(f"- total_segments_per_model: {run_summary['total_segments']}")
    lines.append(f"- dry_run: {run_summary['dry_run']}")
    if run_summary.get("best_model_by_avg_rtf"):
        lines.append(f"- best_model_by_avg_rtf: {run_summary['best_model_by_avg_rtf']}")
    lines.append("")
    lines.append("| model | success | avg_rtf | avg_audio_sec | total_runtime_sec |")
    lines.append("|---|---:|---:|---:|---:|")
    for model in model_summaries:
        success = f"{model['success_count']}/{run_summary['total_segments']}"
        avg_rtf = (
            "n/a" if model["avg_real_time_factor"] is None else str(model["avg_real_time_factor"])
        )
        avg_audio = (
            "n/a"
            if model["avg_audio_duration_sec"] is None
            else str(model["avg_audio_duration_sec"])
        )
        lines.append(
            f"| {model['model_name']} | {success} | {avg_rtf} "
            f"| {avg_audio} | {model['total_runtime_sec']} |"
        )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_benchmark(
    *,
    script_path: Path,
    output_dir: Path,
    models: list[ModelConfig],
    max_segments: int | None = None,
    dry_run: bool = False,
    record_types: set[str] | None = None,
) -> dict[str, Any]:
    rows = read_jsonl(script_path)
    video_id = "unknown-video-id"
    for row in rows:
        if row.get("record_type") == "video_meta":
            if isinstance(row.get("video_id"), str) and row["video_id"]:
                video_id = row["video_id"]
            break

    segments = extract_script_segments(rows, record_types=record_types, max_segments=max_segments)
    generated_at = iso_now_utc()
    output_dir.mkdir(parents=True, exist_ok=True)

    results_rows: list[dict[str, Any]] = []
    model_summaries: list[dict[str, Any]] = []

    for model in models:
        model_rows: list[dict[str, Any]] = []
        model_dir = output_dir / "audio" / _sanitize_segment_token(model.name)
        for segment in segments:
            row = run_single_segment(
                model=model,
                segment=segment,
                model_output_dir=model_dir,
                dry_run=dry_run,
            )
            row["video_id"] = video_id
            results_rows.append(row)
            model_rows.append(row)
        model_summary = summarize_model_results(model.name, model_rows)
        model_summaries.append(model_summary)
        timeline_path = (
            output_dir
            / "timelines"
            / f"{_sanitize_segment_token(model.name)}-narration_timeline.jsonl"
        )
        write_segment_level_timeline(
            video_id=video_id,
            model_name=model.name,
            rows=model_rows,
            output_path=timeline_path,
        )

    best_model = None
    best_rtf = None
    for model_summary in model_summaries:
        value = model_summary.get("avg_real_time_factor")
        if value is None:
            continue
        if best_rtf is None or value < best_rtf:
            best_rtf = value
            best_model = model_summary["model_name"]

    run_summary = {
        "record_type": "benchmark_meta",
        "generated_at": generated_at,
        "video_id": video_id,
        "total_models": len(models),
        "total_segments": len(segments),
        "dry_run": dry_run,
        "best_model_by_avg_rtf": best_model,
    }

    write_jsonl(output_dir / "benchmark_results.jsonl", results_rows)
    (output_dir / "benchmark_meta.json").write_text(
        json.dumps(
            {
                "run_summary": run_summary,
                "model_summaries": model_summaries,
                "models": [asdict(model) for model in models],
                "script_path": str(script_path),
            },
            indent=2,
            ensure_ascii=True,
        )
        + "\n",
        encoding="utf-8",
    )
    write_summary_markdown(
        output_path=output_dir / "benchmark_summary.md",
        run_summary=run_summary,
        model_summaries=model_summaries,
    )
    return {
        "summary": run_summary,
        "models": model_summaries,
        "paths": {
            "results_jsonl": str(output_dir / "benchmark_results.jsonl"),
            "meta_json": str(output_dir / "benchmark_meta.json"),
            "summary_md": str(output_dir / "benchmark_summary.md"),
        },
    }
