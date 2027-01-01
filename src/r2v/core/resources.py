"""Where the non-Python files live: schemas, channels and the capture driver.

A source checkout keeps them at the repository root. An installed wheel carries a
copy inside the package, placed there at build time by ``setup.py``.
"""
from __future__ import annotations

from pathlib import Path

_PACKAGE = Path(__file__).resolve().parents[1]
_CHECKOUT = _PACKAGE.parents[1]


def resource(*parts: str) -> Path:
    packaged = _PACKAGE.joinpath("_data", *parts)
    if packaged.exists():
        return packaged
    return _CHECKOUT.joinpath(*parts)
