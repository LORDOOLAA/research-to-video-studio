"""Voice providers.

A provider turns one scene's text into one audio file and reports what it actually
produced. Nothing here requires an account, a key or a payment, and the default
provider needs nothing at all.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class TTSProvider(Protocol):
    id: str
    requires: tuple[str, ...]

    def probe(self) -> tuple[bool, str]: ...

    def synthesize(self, text: str, out_path: str, voice: str, speed: float) -> dict: ...


def provider_ids() -> list[str]:
    return sorted(PROVIDERS)


def build_provider(provider_id: str, config=None):
    if provider_id not in PROVIDERS:
        raise KeyError(f"unknown voice provider {provider_id!r}; known: {sorted(PROVIDERS)}")
    return PROVIDERS[provider_id](config)


def _load() -> None:
    global PROVIDERS
    if PROVIDERS:
        return
    from .command import CommandProvider
    from .recorded import RecordedProvider
    from .silent import SilentProvider
    from .tone import ToneProvider
    PROVIDERS.update({"silent": SilentProvider, "tone": ToneProvider,
                      "command": CommandProvider, "recorded": RecordedProvider})


PROVIDERS: dict = {}
_load()
