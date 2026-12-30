"""The provider that always works: correctly timed silence.

It is not a placeholder. The pipeline's timing, compositing, assembly and
subtitles all depend on measured durations, and this provider produces exactly the
duration a narration of that text would take at the configured speaking rate. So
the whole pipeline can be exercised, and its output watched, on a machine with no
voice at all.

What it cannot do is give you something to listen to. A channel that wants audio
configures a real provider; the QA report says plainly when narration is silent,
and the acoustic sync check is skipped rather than faked.
"""
from __future__ import annotations

from ....core.media import silence, write_wav
from ...story.script import words


class SilentProvider:
    id = "silent"
    requires: tuple[str, ...] = ()

    def __init__(self, config=None):
        self.config = config
        self.sample_rate = int(config.get("audio.sample_rate", 24000)) if config else 24000
        self.wps = float(config.get("audio.words_per_second", 2.4)) if config else 2.4

    def probe(self) -> tuple[bool, str]:
        return True, "needs nothing; produces timed silence"

    def synthesize(self, text: str, out_path: str, voice: str, speed: float) -> dict:
        count = words(text)
        seconds = max(0.6, count / max(0.1, self.wps * max(0.1, speed)))
        samples = silence(seconds, self.sample_rate)
        write_wav(out_path, samples, self.sample_rate)
        return {"duration_s": round(len(samples) / self.sample_rate, 4),
                "sample_rate": self.sample_rate, "words": count,
                "silent": True, "measured": True}
