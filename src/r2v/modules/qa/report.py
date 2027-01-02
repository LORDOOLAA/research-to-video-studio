"""Assembling the QA report, and deciding what the verdict means.

A render that succeeded is not a pass. The verdict is computed from the checks:
any failure is a failure, and skips are named in the verdict rather than hidden
inside a green tick.
"""
from __future__ import annotations

from ...core.util import now_iso
from . import checks as check_module
from . import media_checks
from . import picture
from .sync import acoustic_offsets, structural_offsets


def picture_measured(master, config) -> tuple[dict, dict]:
    """The picture gate's numbers and its check. A gate that cannot run fails.

    It used to record a skip when the measurement threw, which made the verdict
    "pass_with_skips" and let publishing proceed with the picture unmeasured. A check that
    reads as coverage and is not is the defect this gate was built to stop, so an
    unmeasurable picture fails the run and says it could not look.
    """
    try:
        found = picture.profile(master)
        check = picture.gate(found, float(config.get("qa.still_ceiling", 10.0)),
                             float(config.get("qa.picture_floor", 2.5)),
                             str(config.get("qa.picture_override", "") or ""))
    except Exception as error:
        found = {"error": str(error)}
        check = picture.gate(found, float(config.get("qa.still_ceiling", 10.0)),
                             float(config.get("qa.picture_floor", 2.5)),
                             str(config.get("qa.picture_override", "") or ""))
    return found, check


def run_checks(context: dict) -> dict:
    config = context["config"]
    timeline = context["timeline"]
    narration = context["narration"]
    scenes = context["scenes"]
    script = context["script"]
    ledger = context["ledger"]
    analysis = context.get("analysis")
    master = context["master"]
    facts = context.get("render_facts", {})
    fps = int(config.get("video.fps", 30))
    width = int(config.get("video.width", 1920))
    height = int(config.get("video.height", 1080))
    max_offset = float(config.get("audio.max_offset_ms", 120))

    structural = structural_offsets(timeline, narration)
    silent = bool(context.get("silent_narration"))
    acoustic = ({"worst_ms": None, "per_scene": [],
                 "skipped": "narration is silent by design; acoustic sync not measurable"}
                if silent else acoustic_offsets(master, narration, timeline))

    # The finished-picture gate. It measures the muxed master, because the pipeline
    # checks were all passing a film nobody could watch: the clips were the right
    # length and the picture was dead. It warns here and fails at publish, so a preview
    # is still reviewable and a publishing kit is not built on dead time.
    found, picture_check = picture_measured(master, config)

    results = [
        picture_check,
        check_module.frames_present(timeline, fps),
        check_module.resolution_and_rate(timeline, width, height, fps),
        check_module.motion(timeline, float(config.get("qa.min_motion_fraction", 0.35))),
        check_module.backgrounds(timeline, config.identity["ground"],
                                 float(config.get("qa.background_share", 0.97)),
                                 int(config.get("qa.background_delta", 4))),
        check_module.claim_traceability(script, ledger),
        check_module.number_binding(script, (scenes or {}).get("scenes") or [], ledger),
        check_module.ledger_integrity(ledger, analysis),
        check_module.visible_labels(scenes, facts),
        check_module.typography(scenes, int(config.get("direction.min_font_px", 24))),
        check_module.audio_track(master, context.get("loudness", {}), silent,
                                 float(config.get("audio.target_lufs", -16))),
        check_module.subtitles(context.get("subtitles"), timeline),
        media_checks.black_frames(timeline, config.identity["ground"]),
        media_checks.duplicate_frames(timeline),
        media_checks.integrity(master, float(context.get("planned_duration", 0.0))),
        media_checks.transitions(timeline, config.identity["ground"]),
        media_checks.audio_levels(narration, silent),
        media_checks.chapters(context.get("publish"), float(context.get("master_duration", 0.0))),
        media_checks.motion_quality(timeline),
        media_checks.motion_pacing(timeline),
        # Composition is a gate on real engines. The mock engine draws a placeholder
        # bar by design, so a channel that renders only mock clips can turn it off
        # explicitly rather than have the gate pretend the placeholder is composed.
        media_checks.composition(timeline, config.identity["ground"])
        if config.get("qa.composition", True) else
        {"id": "visual.composition", "status": "skip",
         "detail": "qa.composition is off for this channel"},
    ] + check_module.sync(structural, acoustic, max_offset, fps)

    failures = [f"{item['id']}: {item['detail']}" for item in results if item["status"] == "fail"]
    skips = [f"{item['id']}: {item['detail']}" for item in results if item["status"] == "skip"]
    verdict = "fail" if failures else ("pass_with_skips" if skips else "pass")
    return {
        "episode": context.get("episode", ""),
        "generated_at": now_iso(),
        "verdict": verdict,
        "worst_offset_ms": structural["worst_ms"] if acoustic.get("worst_ms") is None
        else max(structural["worst_ms"], acoustic["worst_ms"]),
        "checks": results,
        "failures": failures,
        "skips": skips,
        "sync": {"structural": structural, "acoustic": acoustic},
        "picture": found,
    }
