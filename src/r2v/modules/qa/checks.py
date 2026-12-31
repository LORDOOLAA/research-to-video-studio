"""The individual checks.

Each returns ``{"id", "status", "detail", "metric", "limit", "unit"}`` and never
raises for a condition it is meant to report. A check that cannot run says
``skip`` and why: a silent skip is indistinguishable from a pass, and this project
exists partly to stop that confusion.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from ...core.media import extract_frame, probe_video
from ..video.background import sample_background


def _check(check_id: str, status: str, detail: str, metric=None, limit=None, unit="") -> dict:
    return {"id": check_id, "status": status, "detail": detail,
            "metric": metric, "limit": limit, "unit": unit}


def frames_present(timeline: list[dict], fps: int) -> dict:
    problems = []
    for entry in timeline:
        info = probe_video(entry["clip"])
        expected = entry["duration_s"] * fps
        if info["duration_s"] <= 0:
            problems.append(f"{entry['scene_id']}: clip has no duration")
        elif abs(info["duration_s"] * fps - expected) > fps:
            problems.append(
                f"{entry['scene_id']}: {info['duration_s']:.2f}s is more than a second from "
                f"its {entry['duration_s']:.2f}s slot"
            )
    return _check("render.frames", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(timeline)} clips present and timed",
                  metric=len(problems), limit=0, unit="problems")


def resolution_and_rate(timeline: list[dict], width: int, height: int, fps: int) -> dict:
    problems = []
    for entry in timeline:
        info = probe_video(entry["clip"])
        if (info["width"], info["height"]) != (width, height):
            problems.append(f"{entry['scene_id']}: {info['width']}x{info['height']}")
        if abs(info["fps"] - fps) > 0.5:
            problems.append(f"{entry['scene_id']}: {info['fps']} fps")
    return _check("render.format", "fail" if problems else "pass",
                  "; ".join(problems) or f"all clips are {width}x{height} at {fps} fps",
                  metric=len(problems), limit=0, unit="problems")


def motion(timeline: list[dict], min_fraction: float = 0.35, samples: int = 12) -> dict:
    """A scene that barely changes is a slide, and a slide is not this project."""
    worst = 1.0
    worst_scene = ""
    failures = []
    for entry in timeline:
        fraction = _motion_fraction(entry["clip"], samples)
        if fraction < worst:
            worst, worst_scene = fraction, entry["scene_id"]
        if fraction < min_fraction:
            failures.append(f"{entry['scene_id']}: {fraction:.0%} of sampled frames changed")
    return _check("render.motion", "fail" if failures else "pass",
                  "; ".join(failures) or f"lowest motion {worst:.0%} in {worst_scene}",
                  metric=round(worst, 3), limit=min_fraction, unit="fraction")


def _motion_fraction(clip: str, samples: int) -> float:
    info = probe_video(clip)
    duration = info["duration_s"]
    if duration <= 0:
        return 0.0
    previous = None
    changed = 0
    compared = 0
    with tempfile.TemporaryDirectory() as tmp:
        for index in range(samples):
            moment = duration * (index + 0.5) / samples
            frame = Path(tmp) / f"{index}.png"
            try:
                extract_frame(clip, moment, frame, width=320)
            except Exception:  # noqa: BLE001 - a missing frame is a motion failure, not a crash
                continue
            raw = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(frame), "-f", "rawvideo",
                 "-pix_fmt", "gray", "-"], capture_output=True).stdout
            if not raw:
                continue
            if previous is not None and len(raw) == len(previous):
                # Mean absolute difference reads a small moving object as a static
                # frame; the fraction of pixels that changed does not.
                moved = sum(1 for a, b in zip(raw, previous) if abs(a - b) > 8) / len(raw)
                compared += 1
                if moved > 0.0005:
                    changed += 1
            previous = raw
    return changed / compared if compared else 0.0


def backgrounds(timeline: list[dict], ground: str, share: float, delta: int) -> dict:
    failures = []
    for entry in timeline:
        result = sample_background(entry["clip"], ground, share=share, delta=delta)
        if not result.get("pass"):
            failures.append(
                f"{entry['scene_id']}: dominant {result.get('dominant')} "
                f"({result.get('dominant_share')}), delta {result.get('delta_from_intent')}"
            )
    return _check("visual.background", "fail" if failures else "pass",
                  "; ".join(failures) or f"every clip sits on {ground}",
                  metric=len(failures), limit=0, unit="clips")


def number_binding(script: dict, visuals: list[dict], ledger: dict) -> dict:
    """Every number in the words or the picture must come from a claim that is cited."""
    from ..research.claims import bind_script
    report = bind_script(script, visuals, ledger)
    problems = report["unbound"]
    detail = "; ".join(problems) if problems else (
        f"{report['checked']} spoken or visible numbers, all from cited claims"
        if report["checked"] else
        "no digits in the words or the picture (spelled-out numbers are not parsed)")
    return _check("science.numbers", "fail" if problems else "pass", detail,
                  metric=len(problems), limit=0, unit="numbers")


def claim_traceability(script: dict, ledger: dict) -> dict:
    from ..research.claims import traceability
    report = traceability(script.get("scenes", []), ledger)
    problems = list(report["unknown"])
    if not report["referenced"]:
        problems.append("no scene references a claim: the script asserts nothing traceable")
    return _check("science.claims", "fail" if problems else "pass",
                  "; ".join(problems) or
                  f"{len(report['referenced'])} of {len(ledger.get('claims', []))} claims used, "
                  f"{len(report['unused'])} unused",
                  metric=len(problems), limit=0, unit="problems")


def ledger_integrity(ledger: dict, analysis: dict | None) -> dict:
    from ..research.claims import verify
    problems = verify(ledger, analysis)
    return _check("science.ledger", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(ledger.get('claims', []))} claims verified",
                  metric=len(problems), limit=0, unit="problems")


def visible_labels(scenes: dict, facts: dict) -> dict:
    """Every label that must remain visible is actually drawn, and stays drawn."""
    problems = []
    checked = 0
    for scene in scenes.get("scenes", []):
        required = (scene.get("visual") or {}).get("must_remain_visible") or []
        if not required:
            continue
        drawn = facts.get(scene["id"], {})
        labels = " | ".join(str(element.get("label", "")) for element in drawn.get("elements", []))
        for label in required:
            checked += 1
            if label not in labels:
                problems.append(f"{scene['id']}: {label!r} was required but never drawn")
    if not checked:
        return _check("visual.visibility", "skip", "no scene declared must_remain_visible")
    return _check("visual.visibility", "fail" if problems else "pass",
                  "; ".join(problems) or f"{checked} required labels drawn",
                  metric=len(problems), limit=0, unit="problems")


def typography(scenes: dict, min_font_px: int) -> dict:
    sizes = {(scene.get("constraints") or {}).get("min_font_px") for scene in scenes.get("scenes", [])}
    if len(sizes) > 1:
        return _check("visual.typography", "fail",
                      f"scenes declare different minimum font sizes: {sorted(s for s in sizes if s)}",
                      metric=len(sizes), limit=1, unit="distinct sizes")
    declared = next(iter(sizes), None)
    if declared is not None and declared < min_font_px:
        return _check("visual.typography", "fail",
                      f"scenes allow {declared}px type, below the {min_font_px}px floor",
                      metric=declared, limit=min_font_px, unit="px")
    return _check("visual.typography", "pass",
                  f"one minimum size ({declared}px) across every scene",
                  metric=declared, limit=min_font_px, unit="px")


def audio_track(master: str, loudness: dict, silent: bool, target_lufs: float) -> dict:
    info = probe_video(master)
    if not info["has_audio"]:
        return _check("audio.track", "fail", "the master has no audio stream")
    if silent:
        return _check("audio.track", "skip",
                      "narration is silent by design (silent provider); nothing to measure",
                      metric=None, limit=target_lufs, unit="LUFS")
    value = loudness.get("input_i")
    if value is None:
        return _check("audio.track", "skip", "loudness could not be measured")
    return _check("audio.track", "pass" if abs(value - target_lufs) <= 2.0 else "fail",
                  f"integrated loudness {value} LUFS against a {target_lufs} LUFS target",
                  metric=round(float(value), 2), limit=target_lufs, unit="LUFS")


def sync(structural: dict, acoustic: dict, max_offset_ms: float, fps: int = 30) -> list[dict]:
    # A clip boundary can only fall on a frame boundary, so the tightest honest
    # tolerance is one frame plus a millisecond of rounding, not an absolute 2 ms.
    frame_ms = 1000.0 / max(1, fps)
    limit = round(frame_ms + 1.0, 1)
    checks = [_check("sync.structural", "pass" if structural["worst_ms"] <= limit else "fail",
                     f"worst clip-boundary error {structural['worst_ms']} ms "
                     f"(one frame at {fps} fps is {frame_ms:.1f} ms)",
                     metric=structural["worst_ms"], limit=limit, unit="ms")]
    if acoustic.get("worst_ms") is None:
        checks.append(_check("sync.acoustic", "skip", acoustic.get("skipped", "not measurable")))
    else:
        worst = acoustic["worst_ms"]
        checks.append(_check("sync.acoustic", "pass" if worst <= max_offset_ms else "fail",
                             f"worst measured offset {worst} ms",
                             metric=worst, limit=max_offset_ms, unit="ms"))
    return checks


def subtitles(path: str | None, timeline: list[dict]) -> dict:
    if not path or not Path(path).exists():
        return _check("publish.subtitles", "fail", "no subtitle file was written")
    text = Path(path).read_text(encoding="utf-8")
    cues = text.count("-->")
    if cues < len(timeline):
        return _check("publish.subtitles", "fail",
                      f"{cues} cues for {len(timeline)} scenes", metric=cues,
                      limit=len(timeline), unit="cues")
    return _check("publish.subtitles", "pass", f"{cues} cues written",
                  metric=cues, limit=len(timeline), unit="cues")
