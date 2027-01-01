#!/usr/bin/env python3
"""Fail on anything that looks like a credential or a private path.

This is a coarse net with a deliberate bias: it should catch a key that was pasted
in a hurry, and it should never block a legitimate commit. Anything it flags is
either removed or added to ALLOW with a reason.

    python3 scripts/check_secrets.py [--root .]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATTERNS = {
    "private key block": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "github token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "openai-style key": re.compile(r"\bsk-[A-Za-z0-9]{20,}"),
    "aws access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "google api key": re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    "slack token": re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    "bearer token literal": re.compile(r"Bearer\s+[A-Za-z0-9._-]{24,}"),
    "absolute home path": re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+/"),
}

# Paths that legitimately contain something matching a pattern.
ALLOW = {
    "scripts/check_secrets.py",   # the patterns themselves
}

# One pattern is ignored under vendor/, and only there. Vendored third-party
# projects are committed whole and are not ours to edit; their example files and
# docs quote their authors' own home directories, which is what "absolute home
# path" matches. Nothing else is exempt: every key, token and private-key pattern
# still runs on vendor/, because a key pasted into a vendored file is exactly what
# this scan exists to catch.
IGNORED_UNDER_VENDOR = {"absolute home path"}
VENDOR_PREFIX = "vendor/"

SKIP_DIRS = {".git", "__pycache__", ".r2v", "media", "artifacts", "node_modules", ".venv"}
SKIP_SUFFIXES = {".pyc", ".mp4", ".mov", ".wav", ".mp3", ".png", ".jpg", ".webp", ".gif", ".ogg"}


def scan(root: Path) -> list[tuple[str, int, str, str]]:
    hits = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES:
            continue
        relative = path.relative_to(root).as_posix()
        if relative in ALLOW:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            for label, pattern in PATTERNS.items():
                if label in IGNORED_UNDER_VENDOR and relative.startswith(VENDOR_PREFIX):
                    continue
                if pattern.search(line):
                    hits.append((relative, number, label, line.strip()[:120]))
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    hits = scan(Path(args.root).resolve())
    for relative, number, label, excerpt in hits:
        print(f"{relative}:{number}: {label}: {excerpt}")
    print(f"{len(hits)} finding(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
