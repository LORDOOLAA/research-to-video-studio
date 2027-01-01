"""Typer CLI for the paper2video orchestrator."""

from __future__ import annotations

from pathlib import Path

import typer

from .animation import run_phase3_animation_spec, run_phase3_animation_spec_agentic
from .audio import run_phase6_audio_mux
from .finalqa import run_phase7_final_qa
from .narration import run_phase2_narration
from .orchestrator import (
    dependency_levels,
    load_pipeline_spec,
    run_pipeline,
    topological_order,
)
from .render import run_phase5_template_render
from .timing import run_phase4_scene_timeline

app = typer.Typer(help="Run the paper2video pipeline")


def parse_vars(var_items: list[str]) -> dict[str, str]:
    out: dict[str, str] = {}
    for item in var_items:
        if "=" not in item:
            raise typer.BadParameter(f"Invalid --var entry {item!r}; expected key=value")
        key, value = item.split("=", 1)
        key = key.strip()
        if not key:
            raise typer.BadParameter(f"Invalid --var entry {item!r}; empty key")
        out[key] = value
    return out


@app.command("plan")
def plan_command(
    steps: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
) -> None:
    spec = load_pipeline_spec(steps)
    order = topological_order(spec)
    levels = dependency_levels(spec)

    typer.echo(f"Steps file: {steps}")
    typer.echo("Ordered steps:")
    for idx, sid in enumerate(order, start=1):
        typer.echo(f"{idx}. {sid}")
    typer.echo("Dependency levels:")
    for idx, level in enumerate(levels, start=1):
        typer.echo(f"L{idx}: {', '.join(level)}")


@app.command("run")
def run_command(
    steps: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    run_dir: Path = typer.Option(..., file_okay=False),
    paper_input: str = typer.Option(..., help="Paper URL or paper content reference"),
    var: list[str] = typer.Option(default_factory=list, help="Template var key=value"),
    from_step: str | None = typer.Option(default=None),
    to_step: str | None = typer.Option(default=None),
    no_resume: bool = typer.Option(False, help="Do not load existing run manifest"),
) -> None:
    spec = load_pipeline_spec(steps)
    variables = parse_vars(var)
    manifest = run_pipeline(
        spec=spec,
        run_dir=run_dir,
        paper_input=paper_input,
        variables=variables,
        from_step=from_step,
        to_step=to_step,
        resume=not no_resume,
    )
    typer.echo(f"Run status: {manifest.status}")
    typer.echo(f"Manifest: {run_dir / 'run_manifest.json'}")


@app.command("phase2-narration")
def phase2_narration_command(
    script: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    run_dir: Path = typer.Option(..., file_okay=False),
    models: Path = typer.Option(
        Path(__file__).resolve().parents[2] / "config" / "tts_models_kokoro.json",
        exists=True,
        dir_okay=False,
        readable=True,
    ),
    model_name: str = typer.Option("kokoro-v1-int8-af_heart"),
    record_types: str = typer.Option("chapter,segment,bridge,recap,outro"),
    max_segments: int | None = typer.Option(default=None),
    dry_run: bool = typer.Option(False),
) -> None:
    result = run_phase2_narration(
        script_path=script,
        run_dir=run_dir,
        models_path=models,
        model_name=model_name,
        record_types=record_types,
        max_segments=max_segments,
        dry_run=dry_run,
    )
    typer.echo("Phase-2 narration complete")
    typer.echo(f"Stage dir: {result.stage_dir}")
    typer.echo(f"Canonical timeline: {result.canonical_timeline}")
    typer.echo(f"Selection meta: {result.selection_meta}")


@app.command("phase3-animation-spec")
def phase3_animation_spec_command(
    script: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    narration: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    run_dir: Path = typer.Option(..., file_okay=False),
    agentic: bool = typer.Option(True, "--agentic/--no-agentic"),
    agent_cli: str = typer.Option("codex"),
    agent_model: str | None = typer.Option(default=None),
    skill_path: Path | None = typer.Option(
        default=None,
        exists=True,
        dir_okay=False,
        readable=True,
        help="Optional skill path to inject in each phase-3 segment agent call.",
    ),
    max_workers: int = typer.Option(4),
    max_segments: int | None = typer.Option(default=None),
) -> None:
    if agentic:
        result = run_phase3_animation_spec_agentic(
            script_path=script,
            narration_timeline_path=narration,
            run_dir=run_dir,
            agent_cli=agent_cli,
            agent_model=agent_model,
            skill_path=skill_path,
            max_workers=max_workers,
            max_segments=max_segments,
        )
    else:
        result = run_phase3_animation_spec(
            script_path=script,
            narration_timeline_path=narration,
            run_dir=run_dir,
        )
    typer.echo("Phase-3 animation artifacts complete")
    typer.echo(f"Continuity timeline: {result.continuity_timeline}")
    typer.echo(f"Animation spec: {result.animation_spec}")
    typer.echo(f"Animation review: {result.animation_review}")
    typer.echo(f"Animation plan: {result.animation_plan}")
    typer.echo(f"Review passed: {result.review_passed}")


@app.command("phase4-scene-timeline")
def phase4_scene_timeline_command(
    narration: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    animation_plan: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    run_dir: Path = typer.Option(..., file_okay=False),
    qa_tolerance_sec: float = typer.Option(0.12),
    auto_fix: bool = typer.Option(True, "--auto-fix/--no-auto-fix"),
    template_library: Path | None = typer.Option(
        default=None,
        exists=True,
        dir_okay=False,
        readable=True,
    ),
) -> None:
    result = run_phase4_scene_timeline(
        narration_timeline_path=narration,
        animation_plan_path=animation_plan,
        run_dir=run_dir,
        qa_tolerance_sec=qa_tolerance_sec,
        auto_fix=auto_fix,
        template_library_path=template_library,
    )
    typer.echo("Phase-4 scene timeline complete")
    typer.echo(f"Scene timeline: {result.scene_timeline}")
    typer.echo(f"Fixed scene timeline: {result.scene_timeline_fixed}")
    typer.echo(f"QA report: {result.qa_report}")
    typer.echo(f"QA before fix passed: {result.qa_passed}")
    typer.echo(f"QA after fix passed: {result.qa_fixed_passed}")
    typer.echo(f"Warnings: {len(result.warnings)}")


@app.command("phase5-template-render")
def phase5_template_render_command(
    scene_timeline: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    video_script: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    animation_spec: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    run_dir: Path = typer.Option(..., file_okay=False),
    scene_class: str = typer.Option("TemplateTimeline"),
    out_scene_name: str = typer.Option("generated_template_timeline.py"),
    render: bool = typer.Option(True, "--render/--no-render"),
    manim_dir: Path = typer.Option(Path("manim"), file_okay=False),
    out_video_name: str = typer.Option("template_timeline.mp4"),
    agent_cli: str = typer.Option("codex"),
    agent_model: str | None = typer.Option(default=None),
    skill_path: Path | None = typer.Option(
        default=None,
        exists=True,
        dir_okay=False,
        readable=True,
    ),
    max_workers: int = typer.Option(4),
    ffmpeg_bin: str = typer.Option("ffmpeg"),
) -> None:
    result = run_phase5_template_render(
        scene_timeline_path=scene_timeline,
        video_script_path=video_script,
        animation_spec_path=animation_spec,
        run_dir=run_dir,
        scene_class=scene_class,
        out_scene_name=out_scene_name,
        render=render,
        manim_dir=manim_dir,
        out_video_name=out_video_name,
        agent_cli=agent_cli,
        agent_model=agent_model,
        skill_path=skill_path,
        max_workers=max_workers,
        ffmpeg_bin=ffmpeg_bin,
    )
    typer.echo("Phase-5 template render complete")
    typer.echo(f"Generated scene: {result.generated_scene}")
    typer.echo(f"Codegen manifest: {result.codegen_manifest}")
    if result.rendered_video is not None:
        typer.echo(f"Rendered video: {result.rendered_video}")
    else:
        typer.echo("Rendered video: (skipped)")
    if result.failed_segments:
        typer.echo(
            f"Failed segments ({len(result.failed_segments)}): {', '.join(result.failed_segments)}"
        )


@app.command("phase6-audio-mux")
def phase6_audio_mux_command(
    benchmark_results: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    rendered_video: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    run_dir: Path = typer.Option(..., file_okay=False),
    selection_meta: Path | None = typer.Option(
        default=None,
        exists=True,
        dir_okay=False,
        readable=True,
    ),
    model_name: str | None = typer.Option(default=None),
    ffmpeg_bin: str = typer.Option("ffmpeg"),
    keep_concat_manifest: bool = typer.Option(False),
) -> None:
    result = run_phase6_audio_mux(
        benchmark_results_path=benchmark_results,
        rendered_video_path=rendered_video,
        run_dir=run_dir,
        selection_meta_path=selection_meta,
        model_name=model_name,
        ffmpeg_bin=ffmpeg_bin,
        keep_concat_manifest=keep_concat_manifest,
    )
    typer.echo("Phase-6 audio mux complete")
    typer.echo(f"Selected model: {result.selected_model}")
    typer.echo(f"Narration clips: {result.clip_count}")
    typer.echo(f"Narration audio: {result.narration_audio}")
    typer.echo(f"Final video: {result.final_video}")


@app.command("phase7-final-qa")
def phase7_final_qa_command(
    scene_timeline_fixed: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    qa_report: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    final_video: Path = typer.Option(..., exists=True, dir_okay=False, readable=True),
    run_dir: Path = typer.Option(..., file_okay=False),
    sync_tolerance_sec: float = typer.Option(0.12),
    ffprobe_bin: str = typer.Option("ffprobe"),
) -> None:
    result = run_phase7_final_qa(
        scene_timeline_fixed_path=scene_timeline_fixed,
        qa_report_path=qa_report,
        final_video_path=final_video,
        run_dir=run_dir,
        sync_tolerance_sec=sync_tolerance_sec,
        ffprobe_bin=ffprobe_bin,
    )
    typer.echo("Phase-7 final QA complete")
    typer.echo(f"Final report: {result.report_path}")
    typer.echo(f"Passed: {result.passed}")


def main() -> None:
    app()
