from __future__ import annotations

import json
from pathlib import Path

import pytest

from paper2video.finalqa.phase7 import run_phase7_final_qa

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_phase7_final_qa_passes_with_expected_streams(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    scene_timeline_fixed = FIXTURES_DIR / "scene_timeline.jsonl"
    qa_report = FIXTURES_DIR / "qa_report.json"
    final_video = tmp_path / "final.mp4"
    final_video.write_bytes(b"video")

    def fake_ffprobe_json(path: Path, *, ffprobe_bin: str) -> dict[str, object]:
        del path, ffprobe_bin
        return {
            "streams": [
                {"codec_type": "video", "codec_name": "h264"},
                {"codec_type": "audio", "codec_name": "aac"},
            ],
            "format": {"duration": "10.0"},
        }

    monkeypatch.setattr("paper2video.finalqa.phase7._ffprobe_json", fake_ffprobe_json)

    result = run_phase7_final_qa(
        scene_timeline_fixed_path=scene_timeline_fixed,
        qa_report_path=qa_report,
        final_video_path=final_video,
        run_dir=tmp_path / "run",
        sync_tolerance_sec=0.12,
    )
    assert result.passed is True
    payload = json.loads(result.report_path.read_text(encoding="utf-8"))
    assert payload["status"] == "passed"
