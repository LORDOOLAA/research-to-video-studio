"""Put a voice on an act: one track, placed by scene, measured not assumed.

The clock binds a camera move to a word; this module is what makes the word real.
Each scene's narration is a file, and the act's scene windows say where it belongs,
so the track is built by placing measured speech at the scene's own start time rather
than by hoping one continuous read lines up.

Two refusals, both the same class as a stale artifact:

* a scene whose speech runs past its window would be talking over the next scene, so
  the placement refuses and names the scene and the overrun;
* a scene with speech but no window in the act refuses, because there is nowhere to
  put it.

Word times are spread across the measured speech of each scene and reported as
estimated, so a cue resolved against this clock is honest about what it stands on. A
provider that returns real word timings can carry them instead; the shape is the same.
"""
from __future__ import annotations

import re
from pathlib import Path

from ..core.media import run, wav_duration


class VoiceError(RuntimeError):
    """Narration that cannot be placed on this act."""


def _windows(act: dict) -> dict[str, dict]:
    return {scene.get("id"): scene for scene in (act.get("scenes") or [])}


def _words_of(segment: dict) -> list[str]:
    return re.findall(r"[a-z0-9']+", str(segment.get("text", "")).lower())


def place_voice(act: dict, narration: dict, wavs: dict[str, str | Path],
                out_path: str | Path, lead_in: float = 0.4) -> dict:
    """Build one audio track of exactly the act's duration, or refuse.

    ``wavs`` maps a scene id to the file that scene's narration was measured into.
    ``lead_in`` is the pause between a scene's window opening and its first word, so
    the first syllable does not land on the scene boundary.
    """
    from ..core.media import FFMPEG

    duration = float(act.get("duration_s") or 0.0)
    if duration <= 0:
        raise VoiceError("an act needs duration_s before a voice can be placed on it")
    windows = _windows(act)
    for scene_id in wavs:
        if scene_id not in windows:
            raise VoiceError(f"{scene_id}: a narration file for a scene the act does not have")
    segments = narration.get("scenes") or narration.get("segments") or []
    placements: list[dict] = []
    for segment in segments:
        scene_id = segment.get("id") or segment.get("scene_id")
        path = wavs.get(scene_id)
        if path is None:
            continue
        window = windows.get(scene_id)
        if window is None:
            raise VoiceError(f"{scene_id}: narration for a scene the act does not have")
        speech = wav_duration(path)
        at = float(window.get("start_s", 0.0)) + lead_in
        window_end = float(window.get("end_s", duration))
        if at + speech > window_end + 1e-6:
            raise VoiceError(
                f"{scene_id}: {speech:.2f}s of speech starting at {at:.2f}s runs "
                f"{at + speech - window_end:.2f}s past the scene's {window_end:.2f}s window - "
                f"shorten the read or give the scene more time"
            )
        placements.append({"id": scene_id, "path": str(path), "start_s": round(at, 3),
                           "speech_s": round(speech, 3)})

    if not placements:
        raise VoiceError("no narration file matched a scene in this act")

    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [FFMPEG, "-v", "error", "-y"]
    for item in placements:
        cmd += ["-i", item["path"]]
    # A silent bed of the act's exact length, with each read delayed into place.
    cmd += ["-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=48000:cl=mono"]
    filters = []
    labels = []
    bed = len(placements)
    for index, item in enumerate(placements):
        delay = int(round(item["start_s"] * 1000))
        filters.append(f"[{index}:a]aresample=48000,adelay={delay}|{delay}[v{index}]")
        labels.append(f"[v{index}]")
    filters.append("".join(labels) + f"[{bed}:a]amix=inputs={len(placements) + 1}:"
                                      "duration=longest:dropout_transition=0[mix]")
    # amix stops at its longest input, which can be a two-second read; the bed is the
    # act's length, so pad to it and trim to it rather than trusting the mix.
    filters.append(f"[mix]apad=whole_dur={duration:.3f},atrim=0:{duration:.3f}[out]")
    cmd += ["-filter_complex", ";".join(filters), "-map", "[out]",
            "-ac", "1", "-ar", "48000", str(out_path)]
    run(cmd)
    return {"path": str(out_path), "duration_s": duration, "placements": placements}


def clock_from_voice(act: dict, narration: dict, wavs: dict[str, str | Path],
                     lead_in: float = 0.4) -> dict:
    """Narration with word times spread across each measured read, marked estimated.

    The result is the shape ``build_clock`` reads: each scene carries ``words`` with
    times relative to the scene's start, so a cue resolves to an absolute act time
    that matches where the voice actually is.
    """
    windows = _windows(act)
    segments = []
    for segment in narration.get("scenes") or narration.get("segments") or []:
        scene_id = segment.get("id") or segment.get("scene_id")
        path = wavs.get(scene_id)
        if path is None or scene_id not in windows:
            continue
        tokens = _words_of(segment)
        speech = wav_duration(path)
        step = speech / max(1, len(tokens))
        words = [{"word": token, "start_s": round(lead_in + index * step, 4),
                  "end_s": round(lead_in + (index + 1) * step, 4)}
                 for index, token in enumerate(tokens)]
        segments.append({"id": scene_id, "text": segment.get("text", ""), "words": words,
                         "speech_s": round(speech, 4), "estimated": True})
    return {"scenes": segments, "measured": True}


def _speech_runs(path: str | Path, noise_db: float = -35.0, min_gap: float = 0.10) -> list[tuple[float, float]]:
    """The stretches of a file that carry speech, from ffmpeg's silence detector."""
    import subprocess

    from ..core.media import FFMPEG

    out = subprocess.run([FFMPEG, "-hide_banner", "-i", str(path), "-af",
                          f"silencedetect=noise={noise_db}dB:d={min_gap}", "-f", "null", "-"],
                         capture_output=True, text=True)
    text = out.stderr
    starts = [float(v) for v in re.findall(r"silence_start: ([\d.]+)", text)]
    ends = [float(v) for v in re.findall(r"silence_end: ([\d.]+)", text)]
    total = wav_duration(path)
    gaps = []
    for start, end in zip(starts, ends):
        gaps.append((max(0.0, start), min(total, end)))
    runs: list[tuple[float, float]] = []
    cursor = 0.0
    for start, end in gaps:
        if start > cursor + 1e-3:
            runs.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < total - 1e-3:
        runs.append((cursor, total))
    # A 40 ms blip is a breath or a click, not a phrase: fold it into its neighbour
    # rather than letting it claim a word of its own.
    merged: list[list[float]] = []
    for start, end in runs:
        if merged and end - start < 0.15:
            merged[-1][1] = end
        else:
            merged.append([start, end])
    if len(merged) > 1 and merged[0][1] - merged[0][0] < 0.15:
        merged[1][0] = merged[0][0]
        merged.pop(0)
    return [(round(a, 4), round(b, 4)) for a, b in merged]


def word_times_from_audio(path: str | Path, text: str) -> dict:
    """Word times inside one read: phrase boundaries measured, words placed inside them.

    Silence detection finds where the speaker drew breath, which is a measured fact
    about the file. Words are then placed inside each phrase in proportion to their
    length, so a cue on a word that starts a phrase is exact and a cue mid-phrase is
    good to a fraction of a second. Reported as estimated, with the measured anchors
    kept, because a caller must be able to tell which numbers are which.
    """
    tokens = _words_of({"text": text})
    runs = _speech_runs(path)
    if not tokens or not runs:
        return {"words": [], "estimated": True, "anchors": []}
    # Sentence boundaries first: the longest pauses are where sentences break, so a
    # cue on a word that opens a sentence lands on a measured moment.
    sentences = [part for part in re.split(r"(?<=[.!?])\s+", text.strip()) if part.strip()]
    boundaries: list[int] = []
    if len(sentences) > 1 and len(runs) > 1:
        pauses = [(runs[index + 1][0] - runs[index][1], index) for index in range(len(runs) - 1)]
        boundaries = sorted(index for _, index in sorted(pauses, reverse=True)[:len(sentences) - 1])
    groups: list[list[tuple[float, float]]] = []
    cursor = 0
    for index in boundaries:
        groups.append(runs[cursor:index + 1])
        cursor = index + 1
    groups.append(runs[cursor:])
    if len(groups) != len(sentences):
        groups = [runs]
        sentences = [text]

    words: list[dict] = []
    for sentence, group in zip(sentences, groups):
        chunk = _words_of({"text": sentence})
        if not chunk:
            continue
        spans = [end - start for start, end in group]
        total = sum(spans) or 1.0
        counts = [max(1, round(len(chunk) * span / total)) for span in spans]
        while sum(counts) > len(chunk):
            counts[counts.index(max(counts))] -= 1
        while sum(counts) < len(chunk):
            counts[counts.index(min(counts))] += 1
        index = 0
        for (start, end), count in zip(group, counts):
            piece = chunk[index:index + count]
            index += count
            weights = [len(token) + 1 for token in piece]
            weight = sum(weights) or 1
            at = start
            for token, share in zip(piece, weights):
                length = (end - start) * share / weight
                words.append({"word": token, "start_s": round(at, 4),
                              "end_s": round(at + length, 4)})
                at += length
    return {"words": words, "estimated": True,
            "anchors": [{"start_s": round(a, 4), "end_s": round(b, 4)} for a, b in runs],
            "sentence_boundaries_s": [round(runs[index][0], 4) for index in boundaries]}
