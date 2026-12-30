"""Does the audio sit where the animation expects it?

Two answers, because there are two questions:

*structural*  every clip boundary in the assembled master matches the cumulative
              narration boundary. This always runs and catches the common failure:
              a scene that is a second short, or a concatenation that drifted.
*acoustic*    where each scene's speech actually lands in the master, found by
              correlating energy envelopes. This needs narration with signal in
              it; when the narration is silent it is skipped with a reason rather
              than reported as zero.

The measured number is the worst absolute offset across scenes, in milliseconds,
which is the only figure worth reporting: an average hides the one scene that is
out of place.
"""
from __future__ import annotations

import math

from ...core.media import decode_pcm

HOP_S = 0.01          # 10 ms frames
SEARCH_MS = 300       # how far either side of the expected position to look


def envelope(pcm, sample_rate: int, hop_s: float = HOP_S) -> list[float]:
    hop = max(1, int(sample_rate * hop_s))
    out: list[float] = []
    for start in range(0, len(pcm) - hop + 1, hop):
        total = 0.0
        for index in range(start, start + hop, 4):  # stride 4: plenty for an envelope
            value = pcm[index]
            total += value * value
        out.append(math.sqrt(total / max(1, hop / 4)))
    return out


def structural_offsets(timeline: list[dict], narration: dict) -> dict:
    """Compare where each clip actually ends in the assembled file with the plan.

    The reference is the measured duration of each clip on disk, summed in order,
    because that is what concatenation produces. Comparing against the narration
    instead would report a false failure whenever a scene is held longer than its
    speech, which is a legitimate editorial choice.
    """
    from ...core.media import probe_video

    cursor = 0.0
    worst = 0.0
    per_scene: list[dict] = []
    for entry in timeline:
        try:
            actual = probe_video(entry["clip"])["duration_s"]
        except Exception:  # noqa: BLE001 - an unreadable clip is reported as a large error
            actual = 0.0
        cursor += actual
        error_ms = abs(cursor - float(entry["end_s"])) * 1000.0
        per_scene.append({"scene_id": entry["scene_id"], "error_ms": round(error_ms, 2),
                          "actual_end_s": round(cursor, 3),
                          "planned_end_s": round(float(entry["end_s"]), 3)})
        worst = max(worst, error_ms)
    return {"worst_ms": round(worst, 2), "per_scene": per_scene}


def acoustic_offsets(master: str, narration: dict, timeline: list[dict],
                     sample_rate: int = 8000) -> dict:
    pcm = decode_pcm(master, sample_rate=sample_rate)
    master_env = envelope(pcm, sample_rate)
    hop_ms = HOP_S * 1000.0
    search = int(SEARCH_MS / hop_ms)

    per_scene: list[dict] = []
    worst = 0.0
    measured = 0
    for entry in timeline:
        segment = next((s for s in narration["segments"] if s["id"] == entry["scene_id"]), None)
        if segment is None:
            continue
        seg_pcm = decode_pcm(segment["path"], sample_rate=sample_rate)
        seg_env = envelope(seg_pcm, sample_rate)
        if not seg_env or max(seg_env) < 1e-5:
            per_scene.append({"scene_id": entry["scene_id"], "offset_ms": None,
                              "note": "segment carries no signal"})
            continue
        expected = int(round(entry["start_s"] * 1000.0 / hop_ms))
        best_lag, best_score = 0, -1.0
        for lag in range(-search, search + 1):
            start = expected + lag
            if start < 0 or start + len(seg_env) > len(master_env):
                continue
            score = sum(a * b for a, b in zip(seg_env, master_env[start:start + len(seg_env)]))
            if score > best_score:
                best_score, best_lag = score, lag
        if best_score <= 0:
            per_scene.append({"scene_id": entry["scene_id"], "offset_ms": None,
                              "note": "no correlation found in the search window"})
            continue
        offset_ms = best_lag * hop_ms
        measured += 1
        worst = max(worst, abs(offset_ms))
        per_scene.append({"scene_id": entry["scene_id"], "offset_ms": round(offset_ms, 1)})

    if not measured:
        return {"worst_ms": None, "per_scene": per_scene,
                "skipped": "no scene carried measurable signal (silent narration)"}
    return {"worst_ms": round(worst, 1), "per_scene": per_scene}
