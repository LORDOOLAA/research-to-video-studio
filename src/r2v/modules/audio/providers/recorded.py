"""Audio you recorded or generated yourself, one file per scene.

``r2v narrate --provider recorded`` writes each scene's text to
``<project>/voice/<scene>.txt`` and reads ``<project>/voice/<scene>.wav`` (or
.mp3, .m4a, .flac, .ogg) back. Nothing is called over the network.

If a scene's text changes, its ``.txt`` is rewritten and audio older than it is
refused, so an old take is not laid under new words.
"""
from __future__ import annotations

import os
from pathlib import Path

from ....core.errors import StageError
from ....core.media import run, wav_duration, wav_info

SUFFIXES = (".wav", ".mp3", ".m4a", ".flac", ".ogg")


class RecordedProvider:
    id = "recorded"
    requires: tuple[str, ...] = ("ffmpeg",)

    def __init__(self, config=None):
        self.config = config
        self.sample_rate = int(config.get("audio.sample_rate", 24000)) if config else 24000

    def probe(self) -> tuple[bool, str]:
        return True, "reads <project>/voice/<scene>.wav|mp3|m4a|flac|ogg"

    def prepare(self, script: dict, voice_dir: str | Path) -> None:
        """Write the text to read, and refuse before any work if a take is missing or old."""
        folder = Path(voice_dir)
        folder.mkdir(parents=True, exist_ok=True)
        problems = []
        for scene in script.get("scenes", []):
            sid, text = scene["id"], scene.get("narration", "").strip() + "\n"
            takes = [folder / (sid + s) for s in SUFFIXES if (folder / (sid + s)).is_file()]
            note = folder / (sid + ".txt")
            if not note.is_file() or note.read_text(encoding="utf-8") != text:
                first = not note.is_file()
                note.write_text(text, encoding="utf-8")
                if first and takes:
                    stamp = min(take.stat().st_mtime for take in takes)
                    os.utime(note, (stamp, stamp))
            if not takes:
                problems.append(f"{sid}: no audio yet")
            elif len(takes) > 1:
                problems.append(f"{sid}: more than one audio file, keep one")
            elif takes[0].stat().st_mtime < note.stat().st_mtime:
                problems.append(f"{sid}: the audio is older than the text, record it again")
        if problems:
            raise StageError(f"the texts to read are in {folder}\n  " + "\n  ".join(problems))

    def synthesize(self, text: str, out_path: str, voice: str, speed: float) -> dict:
        out = Path(out_path)
        folder = out.parents[2] / "voice"
        take = next(folder / (out.stem + s) for s in SUFFIXES if (folder / (out.stem + s)).is_file())
        out.parent.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-v", "error", "-y", "-i", str(take), "-ar", str(self.sample_rate),
             "-ac", "1", "-c:a", "pcm_s16le", str(out)])
        return {"duration_s": wav_duration(out), "sample_rate": wav_info(out)["sample_rate"],
                "words": len(text.split()), "silent": False, "measured": True}
