"""Phase-6 narration concat + mux over rendered template video."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from paper2video.contracts.io import read_jsonl


@dataclass(frozen=True)
class Phase6Result:
    selected_model: str
    concat_manifest: Path
    narration_audio: Path
    final_video: Path
    clip_count: int


def _select_model_name(
    *,
    benchmark_rows: list[dict[str, Any]],
    model_name: str | None,
    selection_meta_path: Path | None,
) -> str:
    available = sorted(
        {
            row["model_name"]
            for row in benchmark_rows
            if row.get("record_type") == "benchmark_result"
            and row.get("success") is True
            and isinstance(row.get("model_name"), str)
            and row["model_name"]
        }
    )
    if not available:
        raise ValueError("No successful benchmark_result model names found")

    if model_name:
        if model_name not in available:
            raise ValueError(f"Requested model {model_name!r} not found in benchmark rows")
        return model_name

    if selection_meta_path and selection_meta_path.exists():
        data = json.loads(selection_meta_path.read_text(encoding="utf-8"))
        selected = data.get("selected_model")
        if isinstance(selected, str) and selected in available:
            return selected

    if len(available) != 1:
        raise ValueError(
            f"Multiple models found in benchmark results: {available}. "
            "Pass model_name or selection_meta_path."
        )
    return available[0]


def _collect_audio_clips(
    *,
    benchmark_rows: list[dict[str, Any]],
    selected_model: str,
) -> list[Path]:
    rows = [
        row
        for row in benchmark_rows
        if row.get("record_type") == "benchmark_result"
        and row.get("success") is True
        and row.get("model_name") == selected_model
    ]
    rows.sort(key=lambda row: int(row.get("order_index", 0)))
    clips: list[Path] = []
    for idx, row in enumerate(rows, start=1):
        wav = row.get("output_wav")
        if not isinstance(wav, str) or not wav:
            raise ValueError(f"benchmark row {idx}: missing output_wav")
        path = Path(wav)
        if not path.exists():
            raise ValueError(f"Audio clip missing: {path}")
        clips.append(path)
    if not clips:
        raise ValueError(f"No successful audio clips found for model {selected_model!r}")
    return clips


def _write_concat_manifest(path: Path, clips: list[Path]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for clip in clips:
        quoted = str(clip.resolve()).replace("'", "'\\''")
        lines.append(f"file '{quoted}'")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run_cmd(command: list[str]) -> None:
    proc = subprocess.run(command, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(command)}\n"
            f"stdout:\n{proc.stdout}\n"
            f"stderr:\n{proc.stderr}\n"
        )


def run_phase6_audio_mux(
    *,
    benchmark_results_path: Path,
    rendered_video_path: Path,
    run_dir: Path,
    selection_meta_path: Path | None = None,
    model_name: str | None = None,
    ffmpeg_bin: str = "ffmpeg",
    keep_concat_manifest: bool = False,
) -> Phase6Result:
    if not benchmark_results_path.exists():
        raise ValueError(f"Benchmark results not found: {benchmark_results_path}")
    if not rendered_video_path.exists():
        raise ValueError(f"Rendered video not found: {rendered_video_path}")

    benchmark_rows = read_jsonl(benchmark_results_path)
    selected_model = _select_model_name(
        benchmark_rows=benchmark_rows,
        model_name=model_name,
        selection_meta_path=selection_meta_path,
    )
    clips = _collect_audio_clips(
        benchmark_rows=benchmark_rows,
        selected_model=selected_model,
    )

    run_dir.mkdir(parents=True, exist_ok=True)
    concat_manifest = run_dir / "narration.concat.txt"
    narration_audio = run_dir / "narration.full.wav"
    final_video = run_dir / "template_timeline.with_narration.mp4"
    _write_concat_manifest(concat_manifest, clips)

    concat_cmd = [
        ffmpeg_bin,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_manifest),
        "-c:a",
        "pcm_s16le",
        str(narration_audio),
    ]
    _run_cmd(concat_cmd)

    mux_cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(rendered_video_path),
        "-i",
        str(narration_audio),
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-shortest",
        str(final_video),
    ]
    _run_cmd(mux_cmd)

    if not keep_concat_manifest and concat_manifest.exists():
        concat_manifest.unlink()

    return Phase6Result(
        selected_model=selected_model,
        concat_manifest=concat_manifest,
        narration_audio=narration_audio,
        final_video=final_video,
        clip_count=len(clips),
    )
