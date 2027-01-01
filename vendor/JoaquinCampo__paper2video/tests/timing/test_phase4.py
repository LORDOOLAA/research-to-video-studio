from __future__ import annotations

import json
from pathlib import Path

from paper2video.timing import run_phase4_scene_timeline

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_phase4_scene_timeline_outputs(tmp_path: Path) -> None:
    result = run_phase4_scene_timeline(
        narration_timeline_path=FIXTURES_DIR / "narration_timeline.jsonl",
        animation_plan_path=FIXTURES_DIR / "animation_plan.jsonl",
        run_dir=tmp_path,
        qa_tolerance_sec=0.12,
        auto_fix=True,
    )
    assert result.scene_timeline.exists()
    assert result.scene_timeline_fixed.exists()
    assert result.qa_report.exists()
    qa = json.loads(result.qa_report.read_text(encoding="utf-8"))
    assert qa["status"] == "passed"
    assert qa["sync_tolerance_sec"] == 0.12
