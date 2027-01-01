#!/usr/bin/env python3
"""Local Kokoro ONNX wrapper for benchmark integration."""

from __future__ import annotations

import argparse
import sys
import wave
from pathlib import Path

import numpy as np  # type: ignore[import-not-found]
from kokoro_onnx import Kokoro  # type: ignore[import-not-found]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Kokoro ONNX TTS")
    parser.add_argument("--text", default="", help="Input text")
    parser.add_argument("--output", required=True, help="Output WAV path")
    parser.add_argument("--model", required=True, help="Path to Kokoro ONNX model")
    parser.add_argument("--voices", required=True, help="Path to voices npz/bin")
    parser.add_argument("--voice", default="af_heart", help="Voice key")
    parser.add_argument("--lang", default="en-us", help="Language code for tokenizer")
    parser.add_argument("--speed", type=float, default=1.0, help="Speaking rate multiplier")
    parser.add_argument("--stdin", action="store_true", help="Read text from stdin")
    return parser.parse_args()


def float_to_int16(audio: np.ndarray) -> np.ndarray:
    clipped = np.clip(audio, -1.0, 1.0)
    return (clipped * 32767.0).astype(np.int16)


def main() -> int:
    args = parse_args()
    text = sys.stdin.read() if args.stdin else args.text
    text = text.strip()
    if not text:
        print("Error: empty input text", file=sys.stderr)
        return 2

    kokoro = Kokoro(model_path=args.model, voices_path=args.voices)
    try:
        audio, sample_rate = kokoro.create(
            text=text,
            voice=args.voice,
            speed=args.speed,
            lang=args.lang,
        )
    except Exception as exc:
        print(f"Kokoro synthesis failed: {exc}", file=sys.stderr)
        return 1

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    pcm = float_to_int16(audio)
    with wave.open(str(output), "wb") as wav_f:
        wav_f.setnchannels(1)
        wav_f.setsampwidth(2)
        wav_f.setframerate(sample_rate)
        wav_f.writeframes(pcm.tobytes())

    print(f"kokoro: wrote {output} ({len(audio) / sample_rate:.3f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
