"""A measurable test signal, one distinct pitch per scene.

This exists so the acoustic sync check has something to measure on a machine with
no voice. Each scene gets a tone at a different frequency, so the check can find
where that scene's audio actually landed in the assembled master and compare it
with where the timeline said it would be.

It is a test instrument, not a narration. A real episode uses a voice provider.
"""
from __future__ import annotations

import math

from ....core.media import write_wav
from ...story.script import words

BASE_HZ = 320.0
STEP_HZ = 70.0


class ToneProvider:
    id = "tone"
    requires: tuple[str, ...] = ()

    def __init__(self, config=None):
        self.config = config
        self.sample_rate = int(config.get("audio.sample_rate", 24000)) if config else 24000
        self.wps = float(config.get("audio.words_per_second", 2.4)) if config else 2.4
        self._index = 0

    def probe(self) -> tuple[bool, str]:
        return True, "needs nothing; generates a pitched test tone per scene"

    def synthesize(self, text: str, out_path: str, voice: str, speed: float) -> dict:
        import array as _array

        frequency = BASE_HZ + STEP_HZ * (self._index % 8)
        self._index += 1
        count = words(text)
        seconds = max(0.6, count / max(0.1, self.wps * max(0.1, speed)))
        total = int(seconds * self.sample_rate)
        samples = _array.array("f", bytes(4 * total))
        amplitude = 0.35
        for index in range(total):
            t = index / self.sample_rate
            edge = min(1.0, index / 240.0, (total - index) / 240.0)
            samples[index] = amplitude * edge * math.sin(2 * math.pi * frequency * t)
        write_wav(out_path, samples, self.sample_rate)
        return {"duration_s": round(total / self.sample_rate, 4),
                "sample_rate": self.sample_rate, "words": count,
                "silent": False, "measured": True, "frequency_hz": frequency}
