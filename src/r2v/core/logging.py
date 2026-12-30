"""Logging that a person can read and a script can grep.

One line per event: ``LEVEL  area  message``. When a project is open, the same
lines are appended to ``.r2v/logs/run.log`` so a run can be reconstructed after
the fact without re-running it.
"""
from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

_LEVELS = {"debug": 10, "info": 20, "warn": 30, "error": 40}
_configured = {"level": 20, "path": None}


def configure(level: str = "info", path: str | Path | None = None) -> None:
    _configured["level"] = _LEVELS.get(level.lower(), 20)
    _configured["path"] = Path(path) if path else None
    if _configured["path"]:
        _configured["path"].parent.mkdir(parents=True, exist_ok=True)


def _emit(level: str, area: str, message: str) -> None:
    if _LEVELS[level] < _configured["level"]:
        return
    stamp = datetime.now().strftime("%H:%M:%S")
    line = f"{stamp} {level.upper():<5} {area:<10} {message}"
    print(line, file=sys.stderr)
    path = _configured["path"]
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")


class Logger:
    def __init__(self, area: str):
        self.area = area

    def debug(self, message: str) -> None:
        _emit("debug", self.area, message)

    def info(self, message: str) -> None:
        _emit("info", self.area, message)

    def warn(self, message: str) -> None:
        _emit("warn", self.area, message)

    def error(self, message: str) -> None:
        _emit("error", self.area, message)


def get_logger(area: str) -> Logger:
    return Logger(area)
