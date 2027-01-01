"""Phase-7 final acceptance QA."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from paper2video.contracts.io import validate_artifact


@dataclass(frozen=True)
class Phase7Result:
    report_path: Path
    passed: bool


def _ffprobe_json(path: Path, *, ffprobe_bin: str) -> dict[str, Any]:
    command = [
        ffprobe_bin,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        str(path),
    ]
    proc = subprocess.run(command, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(
            f"ffprobe failed ({proc.returncode}): {' '.join(command)}\n"
            f"stdout:\n{proc.stdout}\n"
            f"stderr:\n{proc.stderr}\n"
        )
    data = json.loads(proc.stdout or "{}")
    if not isinstance(data, dict):
        raise ValueError("ffprobe output is not a JSON object")
    return data


def run_phase7_final_qa(
    *,
    scene_timeline_fixed_path: Path,
    qa_report_path: Path,
    final_video_path: Path,
    run_dir: Path,
    sync_tolerance_sec: float = 0.12,
    ffprobe_bin: str = "ffprobe",
) -> Phase7Result:
    if not scene_timeline_fixed_path.exists():
        raise ValueError(f"Missing scene timeline fixed: {scene_timeline_fixed_path}")
    if not qa_report_path.exists():
        raise ValueError(f"Missing qa_report.json: {qa_report_path}")
    if not final_video_path.exists():
        raise ValueError(f"Missing final video: {final_video_path}")

    validate_artifact(scene_timeline_fixed_path, artifact_type="scene_timeline")
    qa_report = validate_artifact(qa_report_path, artifact_type="qa_report")

    report = _ffprobe_json(final_video_path, ffprobe_bin=ffprobe_bin)
    streams = report.get("streams")
    if not isinstance(streams, list):
        streams = []
    video_streams = [s for s in streams if isinstance(s, dict) and s.get("codec_type") == "video"]
    audio_streams = [s for s in streams if isinstance(s, dict) and s.get("codec_type") == "audio"]
    has_h264 = any(s.get("codec_name") == "h264" for s in video_streams)
    has_aac = any(s.get("codec_name") == "aac" for s in audio_streams)
    has_video_stream = len(video_streams) > 0
    has_audio_stream = len(audio_streams) > 0

    max_mismatch = float(qa_report.max_scene_audio_mismatch_sec)
    sync_ok = max_mismatch <= sync_tolerance_sec
    qa_status_ok = qa_report.status == "passed"

    checks = {
        "qa_report_passed": qa_status_ok,
        "sync_threshold_ok": sync_ok,
        "has_video_stream": has_video_stream,
        "has_audio_stream": has_audio_stream,
        "codec_video_h264": has_h264,
        "codec_audio_aac": has_aac,
    }
    failures = [name for name, ok in checks.items() if not ok]
    passed = len(failures) == 0

    payload = {
        "status": "passed" if passed else "failed",
        "sync_tolerance_sec": sync_tolerance_sec,
        "max_scene_audio_mismatch_sec": max_mismatch,
        "checks": checks,
        "failures": failures,
        "inputs": {
            "scene_timeline_fixed": str(scene_timeline_fixed_path),
            "qa_report": str(qa_report_path),
            "final_video": str(final_video_path),
        },
    }
    run_dir.mkdir(parents=True, exist_ok=True)
    final_report = run_dir / "final_qa_report.json"
    final_report.write_text(
        json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8"
    )
    return Phase7Result(report_path=final_report, passed=passed)
