from __future__ import annotations

from pathlib import Path

import pytest

from paper2video.animation.phase3_agentic import run_phase3_animation_spec_agentic

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_phase3_agentic_writes_artifacts(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def fake_run_agent(
        *, prompt: str, agent_cli: str, agent_model: str | None
    ) -> dict[str, object]:
        del prompt, agent_cli, agent_model
        return {
            "segment_transformations": [
                "Show baseline state",
                "Transform to target state with causal arrow",
            ],
            "transition_to_next": "handoff to next segment",
            "learning_objective": "Understand the setup.",
            "misconception_target": "Narration alone is enough.",
            "cognitive_operation": "organize",
            "visual_teaching_strategy": "state map",
            "visual_objective": "Make setup visually explicit.",
            "scene_actions": [
                "Beat 1 | Objects: axis frame and node map | Motion: draw axis then fade in nodes with staggered growth | Didactic purpose: establish baseline objects and coordinate frame | Continuity: inherit incoming anchor board unchanged",
                "Beat 2 | Objects: node map and dependency arrows | Motion: transform loose dots into grouped clusters and trace arrows between groups | Didactic purpose: reveal latent structure behind raw examples | Continuity: keep axis and group colors persistent",
                "Beat 3 | Objects: highlighted error tokens and rule path | Motion: pulse error tokens red, then morph them into a single rule path with green highlight | Didactic purpose: correct misconception that memorization already generalizes | Continuity: preserve cluster geometry for next segment",
                "Beat 4 | Objects: summary badge and transition marker | Motion: fade non-essential overlays, zoom into rule path, and pin transition marker on the right edge | Didactic purpose: lock takeaway and prepare handoff to next segment | Continuity: export rule path as required exit anchor",
            ],
            "forbidden_patterns": ["full subtitle duplication"],
            "evidence_of_understanding": ["Viewer can explain the transition."],
            "review": {
                "continuity_score": 0.9,
                "didactic_score": 0.92,
                "visual_clarity_score": 0.91,
                "narration_duplication_score": 0.2,
                "pass": True,
                "notes": ["Looks good"],
            },
            "shot": {
                "visual_template": "concept-intro",
                "visual_intent": "orientation",
            },
        }

    monkeypatch.setattr("paper2video.animation.phase3_agentic._run_agent", fake_run_agent)

    out = run_phase3_animation_spec_agentic(
        script_path=FIXTURES_DIR / "video_script.jsonl",
        narration_timeline_path=FIXTURES_DIR / "narration_timeline.jsonl",
        run_dir=tmp_path,
        max_workers=1,
    )
    assert out.review_passed is True
    assert out.continuity_timeline.exists()
    assert out.animation_spec.exists()
    assert out.animation_review.exists()
    assert out.animation_plan.exists()


def test_phase3_agentic_single_pass_no_quality_gate(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {"n": 0}

    def fake_run_agent(
        *, prompt: str, agent_cli: str, agent_model: str | None
    ) -> dict[str, object]:
        del prompt, agent_cli, agent_model
        calls["n"] += 1
        return {
            "segment_transformations": ["Static text only"],
            "transition_to_next": "handoff",
            "learning_objective": "Objective",
            "misconception_target": "Target",
            "cognitive_operation": "explain",
            "visual_teaching_strategy": "text wall",
            "visual_objective": "Explain using text",
            "scene_actions": [
                "Beat 1 | Objects: text | Motion: show text | Didactic purpose: say it | Continuity: none"
            ],
            "forbidden_patterns": ["none"],
            "evidence_of_understanding": ["None"],
            "review": {
                "continuity_score": 0.5,
                "didactic_score": 0.5,
                "visual_clarity_score": 0.5,
                "narration_duplication_score": 0.9,
                "pass": False,
                "notes": ["failed"],
            },
            "shot": {
                "visual_template": "concept-intro",
                "visual_intent": "orientation",
            },
        }

    monkeypatch.setattr("paper2video.animation.phase3_agentic._run_agent", fake_run_agent)

    out = run_phase3_animation_spec_agentic(
        script_path=FIXTURES_DIR / "video_script.jsonl",
        narration_timeline_path=FIXTURES_DIR / "narration_timeline.jsonl",
        run_dir=tmp_path,
        max_workers=1,
    )
    assert out.review_passed is True
    assert calls["n"] == 1
