from __future__ import annotations

import json
from pathlib import Path

import pytest

from paper2video.audio.phase6 import run_phase6_audio_mux


def _write_wav(path: Path) -> None:
    path.write_bytes(b"RIFF....WAVEfmt ")


def test_phase6_audio_mux_selects_model_from_selection_meta(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    clip1 = tmp_path / "c1.wav"
    clip2 = tmp_path / "c2.wav"
    _write_wav(clip1)
    _write_wav(clip2)

    benchmark = tmp_path / "benchmark_results.jsonl"
    rows = [
        {
            "record_type": "benchmark_result",
            "success": True,
            "model_name": "kokoro-v1-int8-af_heart",
            "order_index": 10,
            "output_wav": str(clip1),
        },
        {
            "record_type": "benchmark_result",
            "success": True,
            "model_name": "kokoro-v1-int8-af_heart",
            "order_index": 20,
            "output_wav": str(clip2),
        },
    ]
    benchmark.write_text(
        "\n".join(json.dumps(row, ensure_ascii=True) for row in rows) + "\n",
        encoding="utf-8",
    )

    selection = tmp_path / "narration_selection.json"
    selection.write_text(
        json.dumps({"selected_model": "kokoro-v1-int8-af_heart"}, ensure_ascii=True),
        encoding="utf-8",
    )

    rendered_video = tmp_path / "template_timeline.mp4"
    rendered_video.write_bytes(b"fake-video")

    def fake_run_cmd(command: list[str]) -> None:
        out = Path(command[-1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"ok")

    monkeypatch.setattr("paper2video.audio.phase6._run_cmd", fake_run_cmd)

    result = run_phase6_audio_mux(
        benchmark_results_path=benchmark,
        rendered_video_path=rendered_video,
        run_dir=tmp_path / "run",
        selection_meta_path=selection,
        ffmpeg_bin="ffmpeg",
    )
    assert result.selected_model == "kokoro-v1-int8-af_heart"
    assert result.clip_count == 2
    assert result.narration_audio.exists()
    assert result.final_video.exists()
