"""The narration clock: a word has a moment, and a camera move can be keyed to it.

An act's camera used to be keyed to fractions of a duration, which is a guess that
survives exactly until the narration is re-recorded. The clock binds the two: every
spoken word has an absolute time in the act, so a keyframe can say "land the push on
the word pairs" instead of "land it at 18 seconds".

The rule that matters is the failure. A cue naming a word that is not in that scene's
narration, or resolving to a moment outside the scene's window, refuses the build.
That is the same class of defect as a stale artifact: a camera move keyed to a word
that has since moved is wrong in a way nobody notices by watching, because it still
looks like a cut, just a slightly late one.
"""
from __future__ import annotations

import re

_WORD = re.compile(r"[a-z0-9']+")


class ClockError(RuntimeError):
    """A cue that cannot be resolved against this narration."""


def _words(text: str) -> list[str]:
    return _WORD.findall(str(text or "").lower())


def build_clock(narration: dict, act: dict) -> dict:
    """Absolute act time for every word, from the narration and the act's windows.

    Accepts the shape the studio already produces: scenes with an id, a duration and
    either word timings or plain text. A scene whose words carry their own times
    keeps them; one that carries only text is spread evenly across its window, which
    is honest for a silent provider and is marked as estimated so a caller can tell.
    """
    windows = {scene.get("id"): scene for scene in (act.get("scenes") or [])}
    clock: dict = {"scenes": {}, "estimated": []}
    for segment in narration.get("scenes") or narration.get("segments") or []:
        scene_id = segment.get("id") or segment.get("scene_id")
        window = windows.get(scene_id)
        if window is None:
            continue
        start = float(window.get("start_s", 0.0))
        end = float(window.get("end_s", start + float(segment.get("duration_s", 0.0))))
        span = max(1e-6, end - start)
        words: list[dict] = []
        timed = segment.get("words") or []
        if timed and all("start_s" in word for word in timed):
            for word in timed:
                words.append({"word": str(word.get("word") or word.get("text") or ""),
                              "start_s": round(start + float(word["start_s"]), 3),
                              "end_s": round(start + float(word.get("end_s", word["start_s"])), 3)})
        else:
            text = segment.get("text") or " ".join(str(word.get("word", "")) for word in timed)
            tokens = _words(text)
            if tokens:
                step = span / len(tokens)
                for index, token in enumerate(tokens):
                    words.append({"word": token, "start_s": round(start + index * step, 3),
                                  "end_s": round(start + (index + 1) * step, 3)})
                clock["estimated"].append(scene_id)
        clock["scenes"][scene_id] = {"start_s": start, "end_s": end, "words": words}
    return clock


def find_word(clock: dict, scene_id: str, word: str, occurrence: int = 1) -> dict:
    """The n-th time a word is spoken in a scene, or a refusal."""
    scene = clock["scenes"].get(scene_id)
    if scene is None:
        raise ClockError(f"no narration for scene {scene_id!r}; the act has no clock for it")
    target = str(word).lower()
    matches = [entry for entry in scene["words"] if entry["word"] == target]
    if not matches:
        spoken = " ".join(entry["word"] for entry in scene["words"])[:160]
        raise ClockError(
            f"the word {word!r} is not spoken in scene {scene_id!r}. That scene says: {spoken!r}"
        )
    if occurrence < 1 or occurrence > len(matches):
        raise ClockError(
            f"the word {word!r} is spoken {len(matches)} time(s) in {scene_id!r}, "
            f"not {occurrence}"
        )
    return matches[occurrence - 1]


def resolve_cue(cue: dict, clock: dict) -> float:
    """Turn {"scene", "word", "occurrence", "anchor", "offset_s"} into an act time."""
    scene_id = cue.get("scene")
    if not scene_id:
        raise ClockError(f"a word cue needs a scene: {cue!r}")
    entry = find_word(clock, scene_id, cue.get("word", ""), int(cue.get("occurrence", 1)))
    moment = entry["start_s"] if cue.get("anchor", "start") == "start" else entry["end_s"]
    moment += float(cue.get("offset_s", 0.0))
    window = clock["scenes"][scene_id]
    if not (window["start_s"] - 1e-6 <= moment <= window["end_s"] + 1e-6):
        raise ClockError(
            f"the cue on {cue.get('word')!r} in {scene_id!r} resolves to {moment:.2f}s, "
            f"outside that scene's window {window['start_s']:.2f}-{window['end_s']:.2f}s"
        )
    return round(moment, 3)


def resolve_camera(act: dict, clock: dict) -> list[dict]:
    """Every camera keyframe, with word-keyed ones turned into times."""
    resolved = []
    for key in act.get("camera") or []:
        key = dict(key)
        cue = key.pop("t_word", None)
        if cue is not None:
            if isinstance(cue, str):
                cue = {"scene": key.pop("scene", None), "word": cue}
            key["t"] = resolve_cue(cue, clock)
            key["keyed_to"] = cue
        resolved.append(key)
    return sorted(resolved, key=lambda key: float(key.get("t", 0.0)))


def check_cues(act: dict, clock: dict) -> list[str]:
    """Every word cue in the act, resolved or refused, as a list of problems."""
    problems = []
    for key in act.get("camera") or []:
        cue = key.get("t_word")
        if cue is None:
            continue
        if isinstance(cue, str):
            cue = {"scene": key.get("scene"), "word": cue}
        try:
            resolve_cue(cue, clock)
        except ClockError as exc:
            problems.append(str(exc))
    return problems
