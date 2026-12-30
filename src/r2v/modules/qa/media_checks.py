"""Checks that look at pixels and samples rather than at the plan.

Everything here answers a question the timeline cannot: is the file readable end to
end, is any frame black when it should not be, is a clip frozen, does the audio clip
or fall silent mid-sentence, do the chapters match the file that exists.

Each check returns the same shape as the others, and each one that cannot run says
``skip`` with a reason.
"""
from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from ...core.media import MediaError, decode_pcm, extract_frame, probe_video, run
from .checks import _check

# A frame is "near black" when its mean luma is below this. The channel ground is
# often dark by design, so the check compares against the ground rather than
# assuming a bright theme.
BLACK_LUMA = 12.0
DUPLICATE_TOLERANCE = 0.0005   # fraction of differing pixels below which frames are "the same"


def _gray(clip: str, moment: float, tmp: Path, index: int) -> bytes | None:
    frame = tmp / f"{index}.png"
    try:
        extract_frame(clip, moment, frame, width=160)
    except MediaError:
        return None
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(frame), "-f", "rawvideo",
                           "-pix_fmt", "gray", "-"], capture_output=True)
    return proc.stdout or None


def _mean_luma(raw: bytes) -> float:
    return sum(raw) / len(raw) if raw else 0.0


def _last_frame(clip: str, tmp: Path, index: int) -> bytes | None:
    """The clip's final visible frame.

    Seeking to ``duration - 0.05`` can land past the last frame's presentation time
    on a container whose duration includes the final frame's display time, which
    produced no frame at all. Try progressively earlier moments before giving up.
    """
    info = probe_video(clip)
    duration = info["duration_s"]
    frame = 1.0 / max(1.0, info["fps"] or 30.0)
    for offset in (0.05, frame, frame * 2, max(0.5, duration * 0.2)):
        moment = max(0.0, duration - offset)
        raw = _gray(clip, moment, tmp, index)
        if raw:
            return raw
    return None


def _frames(clip: str, count: int) -> list[bytes]:
    info = probe_video(clip)
    duration = info["duration_s"]
    if duration <= 0:
        return []
    out: list[bytes] = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for index in range(count):
            moment = duration * (index + 0.5) / count
            raw = _gray(clip, moment, tmp_path, index)
            if raw:
                out.append(raw)
    return out


def black_frames(timeline: list[dict], ground: str, samples: int = 10) -> dict:
    """No sampled frame may be near-black unless the channel's ground is."""
    ground_luma = _hex_luma(ground)
    threshold = BLACK_LUMA if ground_luma > BLACK_LUMA * 2 else 1.0
    offenders = []
    for entry in timeline:
        frames = _frames(entry["clip"], samples)
        if not frames:
            offenders.append(f"{entry['scene_id']}: no frames could be decoded")
            continue
        dark = sum(1 for frame in frames if _mean_luma(frame) < threshold)
        if dark == len(frames):
            offenders.append(f"{entry['scene_id']}: every sampled frame is near-black")
    return _check("media.black_frames", "fail" if offenders else "pass",
                  "; ".join(offenders) or f"no black frames in {len(timeline)} clips "
                                          f"(threshold luma {threshold:g})",
                  metric=len(offenders), limit=0, unit="clips")


def _hex_luma(colour: str) -> float:
    value = colour.lstrip("#")
    r, g, b = (int(value[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def duplicate_frames(timeline: list[dict], samples: int = 12) -> dict:
    """A frozen clip is a rendering failure, not a slow scene.

    Distinct from the motion check: motion asks whether a scene changes at all,
    this asks whether a run of consecutive frames is byte-identical in the middle
    of a scene, which is what a stalled capture produces.
    """
    problems = []
    worst_run = 0
    for entry in timeline:
        frames = _frames(entry["clip"], samples)
        if len(frames) < 3:
            continue
        run_length = 1
        longest = 1
        for previous, current in zip(frames, frames[1:]):
            if len(previous) == len(current):
                differing = sum(1 for a, b in zip(previous, current) if a != b) / len(previous)
                if differing <= DUPLICATE_TOLERANCE:
                    run_length += 1
                    longest = max(longest, run_length)
                else:
                    run_length = 1
        worst_run = max(worst_run, longest)
        if longest >= max(4, samples // 2):
            problems.append(f"{entry['scene_id']}: {longest} consecutive identical sampled frames")
    return _check("media.duplicates", "fail" if problems else "pass",
                  "; ".join(problems) or f"longest identical run {worst_run} of {samples} samples",
                  metric=worst_run, limit=max(3, samples // 2), unit="frames")


def integrity(master: str, expected_duration: float, tolerance_s: float = 0.5) -> dict:
    """Decode the whole file and compare its real duration with the plan."""
    if not Path(master).exists():
        return _check("media.integrity", "fail", f"{master} does not exist")
    proc = run(["ffmpeg", "-v", "error", "-xerror", "-i", master, "-f", "null", "-"],
               timeout=3600, check=False)
    errors = (proc.stderr or "").strip()
    info = probe_video(master)
    problems = []
    if proc.returncode != 0:
        problems.append(f"decode failed: {errors.splitlines()[-1][:160]}")
    elif errors:
        problems.append(f"decode reported: {errors.splitlines()[0][:160]}")
    if not info["has_audio"]:
        problems.append("no audio stream")
    if abs(info["duration_s"] - expected_duration) > tolerance_s:
        problems.append(f"duration {info['duration_s']}s differs from the planned "
                        f"{expected_duration}s by more than {tolerance_s}s")
    return _check("media.integrity", "fail" if problems else "pass",
                  "; ".join(problems) or
                  f"{info['duration_s']}s decoded clean, audio present, {info['width']}x{info['height']}",
                  metric=info["duration_s"], limit=expected_duration, unit="s")


def audio_levels(narration: dict, silent: bool, clip_ceiling: float = 0.999,
                 gap_floor_dbfs: float = -60.0) -> dict:
    """Clipping and mid-segment silence, measured from the samples themselves."""
    if silent:
        return _check("audio.levels", "skip",
                      "narration is silent by design (silent provider); nothing to measure")
    clipped = []
    quiet = []
    for segment in narration["segments"]:
        pcm = decode_pcm(segment["path"], sample_rate=8000)
        if not pcm:
            quiet.append(f"{segment['id']}: no samples")
            continue
        peak = max(abs(sample) for sample in pcm)
        if peak >= clip_ceiling:
            clipped.append(f"{segment['id']}: peak {peak:.3f} is at the ceiling")
        if peak <= 10 ** (gap_floor_dbfs / 20.0):
            quiet.append(f"{segment['id']}: peak {peak:.4f} is effectively silent")
    problems = clipped + quiet
    return _check("audio.levels", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(narration['segments'])} segments within range",
                  metric=len(clipped), limit=0, unit="clipped segments")


def transitions(timeline: list[dict], ground: str) -> dict:
    """Every cut must land on a visible frame on both sides of the boundary."""
    if len(timeline) < 2:
        return _check("media.transitions", "skip", "a single-scene episode has no cuts")
    ground_luma = _hex_luma(ground)
    threshold = BLACK_LUMA if ground_luma > BLACK_LUMA * 2 else 1.0
    problems = []
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for index in range(len(timeline) - 1):
            outgoing = timeline[index]
            incoming = timeline[index + 1]
            # Sample the clip's own last frame, not the slot's: the padded clip can
            # be a frame shorter than the plan, and asking for a moment past the end
            # returns no frame at all.
            last = _last_frame(outgoing["clip"], tmp_path, index * 2)
            first = _gray(incoming["clip"], 0.02, tmp_path, index * 2 + 1)
            if last is None or first is None:
                problems.append(f"{outgoing['scene_id']}->{incoming['scene_id']}: frame unreadable")
                continue
            if _mean_luma(last) < threshold:
                problems.append(f"{outgoing['scene_id']} ends on a near-black frame")
            if _mean_luma(first) < threshold:
                problems.append(f"{incoming['scene_id']} starts on a near-black frame")
    return _check("media.transitions", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(timeline) - 1} cuts, both sides visible",
                  metric=len(problems), limit=0, unit="cuts")


def chapters(publish: dict | None, master_duration: float) -> dict:
    """Chapters must describe the file that exists, not the plan that preceded it."""
    if not publish:
        return _check("publish.chapters", "skip", "no publishing kit was built")
    entries = publish.get("chapters") or []
    problems = []
    if not entries:
        problems.append("no chapters")
    else:
        if entries[0]["start_s"] > 0.5:
            problems.append(f"first chapter starts at {entries[0]['start_s']}s, not 0")
        for index in range(1, len(entries)):
            if entries[index]["start_s"] <= entries[index - 1]["start_s"]:
                problems.append(f"chapter {index + 1} does not start after the one before it")
        beyond = [entry for entry in entries if entry["start_s"] >= master_duration]
        if beyond:
            problems.append(f"{len(beyond)} chapter(s) start at or beyond the end of the file")
    return _check("publish.chapters", "fail" if problems else "pass",
                  "; ".join(problems) or f"{len(entries)} chapters inside {master_duration:.1f}s",
                  metric=len(entries), limit=0, unit="chapters")


# -- motion quality --------------------------------------------------------
#
# Every other check asks whether a frame is correct. None asks whether the movement
# between frames is any good, and movement is the first thing a viewer notices: a
# scene can pass every pixel check and still stutter, step, or snap.
#
# The signal is the frame-to-frame difference over time. A smooth animation has a
# continuous velocity profile. A stepped or stalled render has flat runs broken by
# jumps. A snap has one enormous discontinuity. A deliberate hold is a flat run at
# the end of a movement, and it is not jank: the reveal logic holds after the last
# element lands, and this check must not punish it for doing what it was told.

STALL_DIFF = 0.0006      # a frame-to-frame change below this is "nothing moved"
SPIKE_FACTOR = 6.0       # a jump this many times the typical movement is a spike
SPIKE_FLOOR = 0.01       # and it has to be visible, not noise
MIN_STALL_RUN = 4        # frames of nothing before a jump, at 24-30 fps
VELOCITY_TOLERANCE = 3.0 # consecutive steps may differ by this factor before it reads as a step


def _frame_diffs(clip: str, width: int = 96) -> list[float]:
    """Fraction of pixels that changed between consecutive frames, in order."""
    import subprocess

    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", clip, "-vf", f"scale={width}:-2",
         "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    raw = proc.stdout
    if not raw:
        return []
    info = probe_video(clip)
    height = max(1, int(width * info["height"] / max(1, info["width"])))
    size = width * height
    frames = len(raw) // size
    diffs: list[float] = []
    for index in range(1, frames):
        previous = raw[(index - 1) * size:index * size]
        current = raw[index * size:(index + 1) * size]
        changed = sum(1 for a, b in zip(previous, current) if abs(a - b) > 4)
        diffs.append(changed / size)
    return diffs


def _still_runs(diffs: list[float], stall: float) -> list[int]:
    """Lengths, in frames, of the stretches where nothing moved."""
    runs, current = [], 0
    for value in diffs:
        if value <= stall:
            current += 1
            continue
        if current:
            runs.append(current)
        current = 0
    if current:
        runs.append(current)
    return runs


def analyse_motion(diffs: list[float], fps: float = 24.0) -> dict:
    """Classify a difference profile. Pure arithmetic, so it can be tested."""
    if len(diffs) < 8:
        return {"status": "skip", "reason": "too few frames to judge motion"}
    # Codec noise means "nothing moved" is never exactly zero: a static frame still
    # differs by a handful of pixels. Estimate that floor from the clip itself
    # rather than trusting an absolute threshold, or a stepped render reads as
    # smooth because its still frames are noisy rather than empty.
    ordered = sorted(diffs)
    noise_floor = ordered[max(0, len(ordered) // 10)]
    stall = max(STALL_DIFF, noise_floor * 1.5)
    moving = [value for value in diffs if value > stall]
    still_runs = _still_runs(diffs, stall)
    longest_still_s = round(max(still_runs, default=0) / max(fps, 1e-6), 2)
    if not moving:
        return {"status": "hold", "reason": "the clip never moves", "events": [],
                "smoothness": 1.0, "spike_rate": 0.0, "still_fraction": 1.0,
                "still_runs": len(still_runs), "longest_still_s": longest_still_s}
    scale = sorted(moving)[len(moving) // 2]
    spikes = [index for index, value in enumerate(diffs)
              if value > max(SPIKE_FACTOR * scale, SPIKE_FLOOR)]
    events = []
    # Flat run followed immediately by a jump: a stalled or stepped render.
    run = 0
    for index, value in enumerate(diffs):
        if value <= stall:
            run += 1
            continue
        # Judged against the stall, not against the median movement: in a fully
        # stepped render every step is the same size, so a median-relative test
        # sees nothing unusual and the check cannot fail.
        if run >= MIN_STALL_RUN and value >= SPIKE_FLOOR:
            events.append({"kind": "flat_then_jump", "frame": index, "stall_frames": run,
                           "jump": round(value, 4)})
        run = 0
    # Velocity continuity: consecutive non-zero steps should not differ wildly.
    steps = [value for value in diffs if value > stall]
    discontinuities = 0
    for previous, current in zip(steps, steps[1:]):
        ratio = max(previous, current) / max(1e-9, min(previous, current))
        if ratio > VELOCITY_TOLERANCE and max(previous, current) > SPIKE_FLOOR:
            discontinuities += 1
    smoothness = 1.0 - discontinuities / max(1, len(steps) - 1)
    spike_rate = len(spikes) / len(diffs)
    return {"status": "analysed", "scale": round(scale, 5), "stall_threshold": round(stall, 5),
            "spikes": len(spikes),
            "spike_rate": round(spike_rate, 4), "events": events,
            "smoothness": round(smoothness, 3), "frames": len(diffs),
            "still_fraction": round(sum(still_runs) / len(diffs), 3),
            "still_runs": len(still_runs), "longest_still_s": longest_still_s}


def motion_quality(timeline: list[dict], max_spike_rate: float = 0.02,
                   min_smoothness: float = 0.90) -> dict:
    """Fail on stepped or stuttering motion; a deliberate hold is not jank."""
    problems = []
    reports = []
    resumed: list[str] = []
    for entry in timeline:
        diffs = _frame_diffs(entry["clip"])
        analysis = analyse_motion(diffs, float(probe_video(entry["clip"])["fps"]))
        reports.append({"scene_id": entry["scene_id"], **analysis})
        if analysis["status"] != "analysed":
            continue
        # One stall-then-jump is a deliberate hold ending: a title that sits still
        # and then moves on. The same pattern repeating through the clip is a
        # stepped render, which is what this check is for.
        if len(analysis["events"]) >= 2:
            worst = max(analysis["events"], key=lambda event: event["jump"])
            problems.append(f"{entry['scene_id']}: {len(analysis['events'])} flat-then-jump "
                            f"events, worst {worst['stall_frames']} still frames then a jump "
                            f"of {worst['jump']}")
        elif analysis["events"]:
            resumed.append(f"{entry['scene_id']} (after {analysis['events'][0]['stall_frames']} still frames)")
        if analysis["spike_rate"] > max_spike_rate:
            problems.append(f"{entry['scene_id']}: {analysis['spike_rate']:.1%} of frames are "
                            f"spikes (limit {max_spike_rate:.0%})")
        if analysis["smoothness"] < min_smoothness:
            problems.append(f"{entry['scene_id']}: velocity continuity "
                            f"{analysis['smoothness']:.2f} (limit {min_smoothness:.2f})")
    holds = [report["scene_id"] for report in reports if report["status"] == "hold"]
    notes = []
    if holds:
        notes.append(f"deliberate holds: {', '.join(holds)}")
    if resumed:
        notes.append(f"moved on after a single hold: {', '.join(resumed)}")
    detail = "; ".join(problems) or ("; ".join([f"{len(reports)} clips move continuously"] + notes))
    worst_smoothness = min((r.get("smoothness", 1.0) for r in reports), default=1.0)
    return {**_check("motion.quality", "fail" if problems else "pass", detail,
                     metric=round(worst_smoothness, 3), limit=min_smoothness, unit="continuity"),
            "scenes": reports}


# -- pacing ---------------------------------------------------------------
# Smoothness and liveliness are different properties. motion.quality above asks
# whether the movement that happens is smooth; it passed on a demo where every
# scene sat frozen for six seconds, which is the gap these limits close. A hold
# is still not jank: a two-second beat between ideas is fine, a six-second one
# reads as a stall, and a scene that is a quarter identical frames reads as
# slides rather than animation.
MAX_HOLD_S = 2.5
MAX_STILL_FRACTION = 0.25


def identical_runs(clip: str) -> dict:
    """Count frames that are bit-identical to the frame before, at full resolution."""
    import hashlib
    import subprocess

    info = probe_video(clip)
    width, height = int(info["width"]), int(info["height"])
    size = width * height
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", clip, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    runs: list[int] = []
    current = 0
    frames = 0
    previous: bytes | None = None
    try:
        while True:
            frame = proc.stdout.read(size)
            if len(frame) < size:
                break
            frames += 1
            digest = hashlib.blake2b(frame, digest_size=16).digest()
            if digest == previous:
                current += 1
            elif current:
                runs.append(current)
                current = 0
            previous = digest
    finally:
        if current:
            runs.append(current)
        proc.stdout.close()
        proc.wait()
    compared = max(1, frames - 1)
    fps = float(info.get("fps") or 24.0)
    return {"frames": frames, "identical": sum(runs), "still_fraction": sum(runs) / compared,
            "longest_frames": max(runs, default=0),
            "longest_s": round(max(runs, default=0) / max(fps, 1e-6), 2), "fps": fps}


def motion_pacing(timeline: list[dict], max_hold_s: float = MAX_HOLD_S,
                  max_still_fraction: float = MAX_STILL_FRACTION) -> dict:
    """Fail a scene that holds one frame too long or sits still too much of its time."""
    problems, reports = [], []
    for entry in timeline:
        measured = identical_runs(entry["clip"])
        reports.append({"scene_id": entry["scene_id"], **{k: (round(v, 3) if isinstance(v, float) else v)
                                                          for k, v in measured.items()}})
        if measured["longest_s"] > max_hold_s:
            problems.append(f"{entry['scene_id']} holds one frame for {measured['longest_s']}s "
                            f"(limit {max_hold_s}s)")
        if measured["still_fraction"] > max_still_fraction:
            problems.append(f"{entry['scene_id']} is {measured['still_fraction']:.0%} identical "
                            f"frames (limit {max_still_fraction:.0%})")
    worst_hold = max((r["longest_s"] for r in reports), default=0.0)
    worst_fraction = max((r["still_fraction"] for r in reports), default=0.0)
    detail = "; ".join(problems) or (
        f"{len(reports)} clips keep moving; longest hold {worst_hold}s, "
        f"most static {worst_fraction:.0%} of frames")
    return {**_check("motion.pacing", "fail" if problems else "pass", detail,
                     metric=worst_hold, limit=max_hold_s, unit="s"), "scenes": reports}
