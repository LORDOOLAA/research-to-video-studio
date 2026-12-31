"""Any command-line text-to-speech you already have.

piper, espeak-ng, say, a company script: if it takes text on stdin or a file and
writes an audio file, this provider drives it. The template uses placeholders:

    {text_file}  a UTF-8 file holding this scene's text
    {out}        where to write the audio
    {voice}      the configured voice name
    {speed}      the configured rate multiplier

Example: ``piper --model {voice} --output_file {out} < {text_file}``
"""
from __future__ import annotations

import shlex
import shutil
import subprocess
from pathlib import Path

from ....core.media import wav_duration, wav_info


class CommandProvider:
    id = "command"

    def __init__(self, config=None):
        self.config = config
        self.template = (config.get("audio.command") if config else "") or ""
        self.requires = (shlex.split(self.template)[0],) if self.template else ()

    def probe(self) -> tuple[bool, str]:
        if not self.template:
            return False, "audio.command is not set; give a command template"
        binary = self.requires[0]
        if not shutil.which(binary):
            return False, f"{binary} is not on PATH"
        return True, f"will run {binary}"

    def synthesize(self, text: str, out_path: str, voice: str, speed: float) -> dict:
        out = Path(out_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        text_file = out.with_suffix(".txt")
        text_file.write_text(text, encoding="utf-8")
        # No shell. The template is split into argv and each placeholder is
        # substituted into a single argument, so a voice name or a path can never
        # become a second command. A "< file" redirect is honoured explicitly
        # because the documented piper example uses one.
        tokens = shlex.split(self.template.format(text_file=str(text_file), out=str(out),
                                                 voice=voice, speed=speed))
        stdin = subprocess.DEVNULL
        if "<" in tokens:
            index = tokens.index("<")
            stdin = open(tokens[index + 1], "rb")  # noqa: SIM115 - closed below
            tokens = tokens[:index] + tokens[index + 2:]
        try:
            proc = subprocess.run(tokens, stdin=stdin, capture_output=True, text=True)
        finally:
            if stdin is not subprocess.DEVNULL:
                stdin.close()
        if proc.returncode != 0 or not out.exists():
            raise RuntimeError(
                f"voice command failed ({proc.returncode}): {proc.stderr[-400:] or ' '.join(tokens)}"
            )
        if out.suffix.lower() != ".wav":
            from ....core.media import run
            run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-ar", "24000", "-ac", "1",
                 str(out.with_suffix(".wav"))])
            out = out.with_suffix(".wav")
        info = wav_info(out)
        return {"duration_s": wav_duration(out), "sample_rate": info["sample_rate"],
                "words": len(text.split()), "silent": False, "measured": True}
