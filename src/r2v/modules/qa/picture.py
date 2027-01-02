"""The finished-picture gate: the one check that measures the picture, not the pipeline.

Every other check in this project measures the pipeline. The clips are the right length,
the frames are the right size, the scenes are on the timeline, the audio is in sync, and
the counter equals what is on screen - and a render that passed all of them was
unwatchable, because nothing asked whether the picture ever moved.

The gate is the longest stretch with nothing moving, and the ceiling is ten seconds. The
share of frames that change is the companion floor at 2.5 percent. Both are measured on
every render and both are provisional.

Why the still run carries the gate: the share is an average over every frame pair, and an
average is the wrong instrument for a hole. A film that is brisk for four minutes and dead
for twenty seconds is not four minutes and twenty seconds of film - it is a film with a
hole in it, and the man watching it stopped at the hole. Measured on one implementation
with one set of settings, the rejected master's longest still run was 21.93 s against the
comparison film's 8.30 s, while its share was 2.34 against 4.39: the still run separated
them by 2.6x where the share managed 1.9x, and only the still run names the stretch to fix.

The ceiling of 10 s is as provisional as the floor. It was derived from two films: one at
21.93 s that was rejected, one at 8.30 s that was not. The comparison's own 8.3 s is a hold
its director chose, so a ceiling of 8 would fail a film that was liked, and 10 is a guess
between them. Both numbers must be re-derived from three of our own masters before a pass
means anything.

Three numbers are reported:

- ``longest_still_s``: the longest run with nothing changing. This is the gate.
- ``worst_still_runs``: the three longest, with their start and end times, because a writer
  fixing a scene needs the list and the list costs nothing once the run is measured.
- ``frames_changing_pct`` and ``mean_changed_pct``: the share of frame pairs in which at
  least one percent of the picture changed, and the mean share of the picture that changes.
  The first is the companion floor; the second is the number that reads like "how much of
  the picture moves" and is the one to watch when the numbers are re-derived.

The frame-pair loop is taken from paper2video's ``verify.py`` (MIT, Lunamos): decode to a
small grey grid, compare each frame with the one before, and count what moved by more than
a threshold. Its still-share definition is the wrong measure for this gate and its numpy
dependency is not one this project has, so the same arithmetic is done inside ffmpeg:
``tblend`` differences the frame pair, ``lut`` thresholds it to black and white, and
``signalstats`` reports the mean, which is the share of changed pixels times 255.

What the number does not catch, and it is worth knowing before anyone trusts a pass: a
film could clear the floor by moving a tiny object in every frame while the composition
stays dead. The floor asks whether something changed, not whether anything was worth
watching. That is why the mean changed area is reported beside it and why the longest
still run and the one-frame count stay as diagnostics for a reviewer. It is not a second
gate, deliberately: a threshold nobody has calibrated, multiplied, is a gate that gets
overridden into uselessness.

Diagnostics are reported and never gate. A long hold after a result is legitimate, an
element that appears for one frame is sometimes a flash the scene wanted, and a blank
stretch can be a deliberate breath. What is not legitimate is dead time nobody planned,
and that is a judgement a reviewer makes with these numbers in front of them.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ...core.media import probe_video

# A frame pair counts as changed when this share of the picture moved. One percent, as the
# measure was defined, and not a number that should be tuned to make a film pass.
CHANGE_SHARE = 0.01
# How far a pixel has to move to count as changed, out of 255. Compression noise sits well
# under this and a real move sits well over it.
PIXEL_THRESHOLD = 6
# A frame with less range than this is blank: nothing is drawn on it.
BLANK_SPREAD = 8


def _metadata(path: Path, filters: str, key: str | None = None) -> list[float]:
    """Run one ffmpeg pass and return the value of one metadata key per frame."""
    target = f"metadata=print:key={key}:file=-" if key else "metadata=print:file=-"
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"{filters},{target}",
               "-f", "null", "-"]
    out = subprocess.run(command, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffmpeg could not measure {path}: {out.stderr.strip()[-400:]}")
    values: list[float] = []
    wanted = f"{key}=" if key else None
    for line in out.stdout.splitlines():
        if wanted is None:
            continue
        if line.startswith(wanted):
            try:
                values.append(float(line[len(wanted):]))
            except ValueError:
                continue
    return values


def _frame_ranges(path: Path, width: int, height: int) -> list[float]:
    """Per frame: the range between its darkest and brightest pixel, for blank detection."""
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-vf",
               f"scale={width}:{height}:flags=area,format=gray,signalstats,metadata=print:file=-",
               "-f", "null", "-"]
    out = subprocess.run(command, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"ffmpeg could not measure {path}: {out.stderr.strip()[-400:]}")
    low = high = None
    ranges: list[float] = []
    for line in out.stdout.splitlines():
        if line.startswith("lavfi.signalstats.YMIN="):
            low = float(line.split("=", 1)[1])
        elif line.startswith("lavfi.signalstats.YMAX="):
            high = float(line.split("=", 1)[1])
            if low is not None:
                ranges.append(high - low)
                low = high = None
    return ranges


def _runs(flags: list[bool]) -> list[tuple[int, int]]:
    """Contiguous stretches of True, as (start, length)."""
    found, start = [], None
    for index, flag in enumerate(flags + [False]):
        if flag and start is None:
            start = index
        elif not flag and start is not None:
            found.append((start, index - start))
            start = None
    return found


def profile(master: str | Path, width: int = 480, height: int = 270) -> dict:
    """Every number the picture gate and a reviewer need, from one file."""
    path = Path(master)
    info = probe_video(path)
    fps = info["fps"] or 30.0
    shares = [value / 255.0 for value in _metadata(
        path, f"scale={width}:{height}:flags=area,format=gray,tblend=all_mode=difference,"
              f"lut=y='if(gt(val\\,{PIXEL_THRESHOLD})\\,255\\,0)',signalstats",
        "lavfi.signalstats.YAVG")]
    if not shares:
        raise RuntimeError(f"{path}: no frame pairs to measure")
    changing = [share >= CHANGE_SHARE for share in shares]
    still = _runs([not flag for flag in changing])
    worst = sorted(still, key=lambda run: run[1], reverse=True)[:3]
    spikes = sum(1 for index in range(1, len(shares) - 1)
                 if shares[index] >= 5 * CHANGE_SHARE
                 and shares[index - 1] < CHANGE_SHARE and shares[index + 1] < CHANGE_SHARE)
    ranges = _frame_ranges(path, width, height)
    blank = _runs([span <= BLANK_SPREAD for span in ranges])
    return {
        "master": str(path),
        "duration_s": info["duration_s"],
        "fps": fps,
        "frame_pairs": len(shares),
        "frames_changing_pct": round(100.0 * sum(changing) / len(changing), 2),
        "mean_changed_pct": round(100.0 * sum(shares) / len(shares), 2),
        "longest_still_s": round(max((length for _, length in still), default=0) / fps, 2),
        "still_runs_over_2s": sum(1 for _, length in still if length / fps > 2.0),
        "worst_still_runs": [{"start_s": round(start / fps, 2),
                              "end_s": round((start + length) / fps, 2),
                              "for_s": round(length / fps, 2)}
                             for start, length in worst],
        "one_frame_spikes": spikes,
        "blank_total_s": round(sum(length for _, length in blank) / fps, 2),
        "blank_runs": [{"at_s": round(start / fps, 2), "for_s": round(length / fps, 2)}
                       for start, length in blank if length / fps >= 0.5],
        "measure": {"change_share": CHANGE_SHARE, "pixel_threshold": PIXEL_THRESHOLD,
                    "grid": [width, height], "blank_spread": BLANK_SPREAD},
    }


def gate(found: dict, ceiling_s: float = 10.0, floor_pct: float = 2.5,
         override: str = "") -> dict:
    """Pass, warn or fail, and say why. A gate that cannot run is a skip, never a pass.

    The gate is the longest still run against its ceiling; the share of changing frames is
    reported beside it and never decides on its own, because a film can clear a share floor
    while holding a twenty-second hole.
    """
    longest = found.get("longest_still_s")
    if longest is None:
        # A gate that cannot run is a failure, not a skip. Recording it as a skip made the
        # verdict "pass_with_skips" and let publishing proceed with the picture unmeasured,
        # which is the exact shape of defect this gate exists to stop: a check that reads
        # as coverage and is not. A render with no frames at all lands here too, and a film
        # with no frames is not a film.
        reason = found.get("error") or "the picture could not be measured"
        return {"id": "picture.motion", "status": "fail",
                "detail": f"the picture gate could not run: {reason}. This is not a finding "
                          f"that the picture is fine; it is the gate not having looked.",
                "metric": None, "limit": ceiling_s, "unit": "s still"}
    share = found.get("frames_changing_pct")
    runs = found.get("worst_still_runs") or []
    listed = "; ".join(f"{run['start_s']}s to {run['end_s']}s ({run['for_s']}s)" for run in runs)
    companion = ("the share of changing frames is "
                 f"{share}% against a {floor_pct}% floor"
                 if share is not None else "the share of changing frames was not measured")
    if override.strip():
        return {"id": "picture.motion", "status": "pass",
                "detail": f"longest still run {longest}s against a {ceiling_s}s ceiling; "
                          f"overridden: {override.strip()}. {companion}.",
                "metric": longest, "limit": ceiling_s, "unit": "s still",
                "override": override.strip(), "companion": share,
                "companion_limit": floor_pct, "worst_still_runs": runs}
    if longest <= ceiling_s:
        return {"id": "picture.motion", "status": "pass",
                "detail": f"longest still run {longest}s against a {ceiling_s}s ceiling "
                          f"(worst: {listed or 'none'}); {companion}",
                "metric": longest, "limit": ceiling_s, "unit": "s still",
                "companion": share, "companion_limit": floor_pct,
                "worst_still_runs": runs}
    return {"id": "picture.motion", "status": "warn",
            "detail": f"the longest still run is {longest}s against a {ceiling_s}s ceiling: "
                      f"the film holds a hole. Worst runs: {listed or 'none'}. {companion}. "
                      f"This fails at publish unless a reason is recorded in "
                      f"qa.picture_override.",
            "metric": longest, "limit": ceiling_s, "unit": "s still",
            "companion": share, "companion_limit": floor_pct, "worst_still_runs": runs}


def as_json(found: dict) -> str:
    return json.dumps(found, indent=2, ensure_ascii=False)
