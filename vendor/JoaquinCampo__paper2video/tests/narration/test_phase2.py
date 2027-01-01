from __future__ import annotations

import json
from pathlib import Path

from paper2video.narration.phase2 import run_phase2_narration

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"
PROJECT_ROOT = Path(__file__).resolve().parents[2]


def test_run_phase2_narration_dry_run(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    result = run_phase2_narration(
        script_path=FIXTURES_DIR / "video_script.jsonl",
        run_dir=run_dir,
        models_path=PROJECT_ROOT / "config" / "tts_models_kokoro.json",
        dry_run=True,
    )

    assert result.canonical_timeline.exists()
    assert result.selection_meta.exists()
    payload = json.loads(result.selection_meta.read_text(encoding="utf-8"))
    assert payload["selected_model"] == "kokoro-v1-int8-af_heart"
    assert Path(payload["canonical_narration_timeline"]) == result.canonical_timeline
