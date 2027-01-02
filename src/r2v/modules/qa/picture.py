"""The finished-picture gate: the one check that measures the picture, not the pipeline.

Every other check in this project measures the pipeline. The clips are the right length,
the frames are the right size, the scenes are on the timeline, the audio is in sync, and
the counter equals what is on screen - and a render that passed all of them was
unwatchable, because nothing asked whether the picture ever moved.

The measure is the share of frames in which at least one percent of the picture changes
from the frame before. On the evidence from last night's comparison ours was 1.18 and the
best of six public alternatives was 3.75, and that single number separated them where
every other measure agreed weakly or inverted. The floor is a config value and it is
provisional: it was derived from one failing film (ours, 1.18) and one passing film (the
best comparison, 3.75), which is a factor of 1.5 on each side and far too thin to treat a
pass as meaningful. It must be re-derived from three of our own masters before anyone does.

Two numbers are reported because the evidence supports both readings of the measure and
only one of them is the gate:

- ``frames_changing_pct``: the share of frame pairs in which at least one percent of the
  picture changed. This is the gate, as it was specified.
- ``mean_changed_pct``: the mean share of the picture that changes per frame pair. This is
  the number that reads like "how much of the picture moves", and it is the one to watch
  when the floor is re-derived.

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
        "one_frame_spikes": spikes,
        "blank_total_s": round(sum(length for _, length in blank) / fps, 2),
        "blank_runs": [{"at_s": round(start / fps, 2), "for_s": round(length / fps, 2)}
                       for start, length in blank if length / fps >= 0.5],
        "measure": {"change_share": CHANGE_SHARE, "pixel_threshold": PIXEL_THRESHOLD,
                    "grid": [width, height], "blank_spread": BLANK_SPREAD},
    }


def gate(found: dict, floor_pct: float = 2.5, override: str = "",
         metric: str = "frames") -> dict:
    """Pass, warn or fail, and say why. A gate that cannot run is a skip, never a pass.

    ``metric`` picks which of the two reported numbers the floor applies to: "frames" is
    the share of frame pairs in which at least one percent of the picture changed, which is
    the measure as it was specified; "area" is the mean share of the picture that changes
    per frame pair. Both are measured on every render, so switching is a config value and
    not a rebuild. The floor is provisional either way.
    """
    key = "mean_changed_pct" if metric == "area" else "frames_changing_pct"
    measured = found.get(key)
    if measured is None:
        return {"id": "picture.motion", "status": "skip",
                "detail": "the picture could not be measured", "metric": None,
                "limit": floor_pct, "unit": "% of frames", "metric_name": metric}
    if override.strip():
        return {"id": "picture.motion", "status": "pass",
                "detail": f"{measured}% of frames change; below the {floor_pct}% floor and "
                          f"overridden: {override.strip()}",
                "metric": measured, "limit": floor_pct, "unit": "% of frames",
                "metric_name": metric, "override": override.strip()}
    if measured >= floor_pct:
        return {"id": "picture.motion", "status": "pass",
                "detail": f"{measured}% of frames change at least one percent of the picture "
                          f"(floor {floor_pct}%)",
                "metric": measured, "limit": floor_pct, "unit": "% of frames",
                "metric_name": metric}
    return {"id": "picture.motion", "status": "warn",
            "detail": f"{measured}% of frames change at least one percent of the picture, "
                      f"below the {floor_pct}% floor: the film has dead time in it. "
                      f"Longest still run {found.get('longest_still_s')}s. This fails at "
                      f"publish unless a reason is recorded in qa.picture_override.",
            "metric": measured, "limit": floor_pct, "unit": "% of frames",
            "metric_name": metric}


def as_json(found: dict) -> str:
    return json.dumps(found, indent=2, ensure_ascii=False)
