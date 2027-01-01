from __future__ import annotations

from pathlib import Path

import pytest

from paper2video.render.phase5 import run_phase5_template_render

FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def test_phase5_template_render_generates_segment_scenes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    source_code = (
        "from manimlib import *\n\n"
        "class Seg10_c1_s1(Scene):\n"
        "    def construct(self):\n"
        "        dot = Dot()\n"
        "        self.play(FadeIn(dot), run_time=0.2)\n"
        "        self.play(FadeOut(dot), run_time=0.2)\n"
    )

    def fake_run_agent(*, prompt: str, agent_cli: str, agent_model: str | None) -> str:
        del agent_cli, agent_model
        # The new prompt includes "Write the scene file to: <path>"
        # Extract the source_path from the prompt and write the file
        import re

        match = re.search(r"Write the scene file to:\s*(\S+)", prompt)
        if match:
            path = Path(match.group(1))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(source_code, encoding="utf-8")
        return "Done"

    monkeypatch.setattr("paper2video.render.phase5._run_agent", fake_run_agent)

    result = run_phase5_template_render(
        scene_timeline_path=FIXTURES_DIR / "scene_timeline.jsonl",
        video_script_path=FIXTURES_DIR / "video_script.jsonl",
        animation_spec_path=FIXTURES_DIR / "animation_spec.jsonl",
        run_dir=tmp_path,
        render=False,
        max_workers=1,
    )

    assert result.generated_scene.exists()
    assert result.codegen_manifest.exists()
    assert result.rendered_video is None
    assert result.failed_segments == []
