"""Layered configuration.

Order, last wins: built-in defaults, then ``channels/<name>/channel.json``, then
``R2V_*`` environment variables, then CLI overrides. A channel is a directory of
JSON, never code, so a channel's identity, voice and engine policy can live
outside this repository and cannot fork the framework.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Mapping

from .errors import ConfigError
from .util import deep_merge, dig, read_json

DEFAULTS: dict[str, Any] = {
    "channel": "example",
    "identity": {
        "name": "Example (Paper)",
        "ground": "#F4F1EA",
        "surface": "#FFFFFF",
        "ink": "#1B1B19",
        "ink_dim": "#6B6459",
        "accent": "#C2452D",
        "accent_warm": "#B07A1E",
        "accent_cool": "#2F5D8C",
        "signal": "#8E2B2B",
        "grid": "#D9D2C4",
        "fonts": {"display": "DejaVu Sans", "body": "DejaVu Sans", "mono": "DejaVu Sans Mono"},
        # One type scale for the whole channel. Every engine reads it; no scene
        # invents a size of its own, which is what keeps typography consistent
        # across engines that know nothing about each other.
        "type_scale": [16, 20, 24, 32, 44, 64],
        "safe_area": 0.05,
    },
    "video": {
        "width": 1920,
        "height": 1080,
        "fps": 30,
        "crf": 18,
        "preset": "veryfast",
        "pix_fmt": "yuv420p",
    },
    "audio": {
        "provider": "silent",
        "sample_rate": 24000,
        "target_lufs": -16,
        "max_offset_ms": 120,
        "pause_after_s": 0.6,
        "words_per_second": 2.4,
        "silence_threshold_db": -45.0,
    },
    "engines": {
        "allow": ["svg", "manim", "seecode", "anima", "anatomy", "factory", "teardown", "mock"],
        "deny": [],
        # A channel's taste, as weights. Higher wins ties; it never overrides a
        # capability refusal.
        "preferences": {"svg": 1.0, "manim": 1.0, "seecode": 0.9, "anima": 0.9,
                        "anatomy": 0.8, "factory": 0.7, "teardown": 0.7},
        # Set true only in a channel that accepts a non-commercial engine's terms.
        "allow_noncommercial": False,
        "reuse_penalty": 0.35,
        "roots": {},
    },
    "direction": {
        "min_scene_s": 4.0,
        "max_scene_s": 45.0,
        "min_font_px": 24,
        "allow_transparency": True,
    },
    "story": {"target_minutes": 12.0, "runtime_tolerance_minutes": 4.0},
    "qa": {
        "min_motion_fraction": 0.35,
        "max_offset_ms": 120,
        "background_share": 0.97,
        "background_delta": 4,
        "require_claim_traceability": True,
        "require_every_scene_rendered": True,
    },
    "publish": {
        "target": "dry_run",
        "max_title_chars": 100,
        "max_description_chars": 5000,
        "min_chapters": 3,
        "min_chapter_s": 10,
    },
}

# Environment variable -> dotted configuration path. Kept explicit so a stray
# R2V_ variable can never quietly change behaviour.
ENV_MAP = {
    "R2V_CHANNEL": "channel",
    "R2V_VIDEO_WIDTH": "video.width",
    "R2V_VIDEO_HEIGHT": "video.height",
    "R2V_VIDEO_FPS": "video.fps",
    "R2V_AUDIO_PROVIDER": "audio.provider",
    "R2V_AUDIO_SAMPLE_RATE": "audio.sample_rate",
    "R2V_AUDIO_TARGET_LUFS": "audio.target_lufs",
    "R2V_ENGINES_ALLOW": "engines.allow",
    "R2V_ENGINES_DENY": "engines.deny",
    "R2V_PUBLISH_TARGET": "publish.target",
    "R2V_CHROME": "engines.roots.chrome",
    "R2V_SEECODE_ROOT": "engines.roots.seecode",
    "R2V_ANIMA_ROOT": "engines.roots.anima",
    "R2V_ANATOMY_ROOT": "engines.roots.anatomy",
    "R2V_FACTORY_ROOT": "engines.roots.factory",
    "R2V_TEARDOWN_ROOT": "engines.roots.teardown",
}

_INT_KEYS = {"video.width", "video.height", "video.fps", "audio.sample_rate",
             "direction.min_font_px", "publish.min_chapters"}
_FLOAT_KEYS = {"audio.target_lufs", "audio.max_offset_ms", "story.target_minutes",
               "qa.min_motion_fraction"}


def _set(data: dict, dotted: str, value: Any) -> None:
    cur = data
    parts = dotted.split(".")
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _coerce(dotted: str, raw: str) -> Any:
    if dotted in ("engines.allow", "engines.deny"):
        return [x.strip() for x in raw.split(",") if x.strip()]
    if dotted in _INT_KEYS:
        return int(raw)
    if dotted in _FLOAT_KEYS:
        return float(raw)
    return raw


class Config:
    """Read-only view over the merged configuration."""

    def __init__(self, data: dict, source: Path | None = None):
        self._data = data
        self.source = source

    @classmethod
    def load(
        cls,
        channel: str | None = None,
        root: str | Path | None = None,
        overrides: Mapping[str, Any] | None = None,
        env: Mapping[str, str] | None = None,
    ) -> "Config":
        env = os.environ if env is None else env
        root = Path(root or ".")
        name = channel or env.get("R2V_CHANNEL") or "example"
        data = deep_merge({}, DEFAULTS)
        data["channel"] = name

        source = None
        # A channel can live beside the project (a private workspace) or inside
        # this package (the shipped example). Project-local wins, so a user can
        # override the example channel without editing the package.
        candidates = [root / "channels" / name / "channel.json",
                      Path(__file__).resolve().parents[3] / "channels" / name / "channel.json"]
        channel_file = next((path for path in candidates if path.exists()), candidates[0])
        if channel_file.exists():
            try:
                overlay = read_json(channel_file)
            except Exception as exc:  # noqa: BLE001 - a broken config must say so
                raise ConfigError(f"{channel_file} is not valid JSON: {exc}") from exc
            if not isinstance(overlay, dict):
                raise ConfigError(f"{channel_file} must contain a JSON object")
            overlay.pop("$schema", None)
            data = deep_merge(data, overlay)
            source = channel_file
        elif channel and channel != "example":
            raise ConfigError(
                f"channel {channel!r} not found: {channel_file} does not exist. "
                f"Create it, or omit --channel to use the example channel."
            )

        for var, dotted in ENV_MAP.items():
            raw = env.get(var)
            if raw not in (None, ""):
                try:
                    _set(data, dotted, _coerce(dotted, raw))
                except ValueError as exc:
                    raise ConfigError(f"{var}={raw!r} is not valid for {dotted}: {exc}") from exc

        for dotted, value in (overrides or {}).items():
            if value is None:
                continue
            current = dig(data, dotted)
            # A dict override merges with what is already there; replacing it would
            # silently drop the defaults it did not mention.
            if isinstance(value, dict) and isinstance(current, dict):
                _set(data, dotted, deep_merge(current, value))
            else:
                _set(data, dotted, value)

        _check(data)
        return cls(data, source)

    # -- access ---------------------------------------------------------
    def get(self, dotted: str, default: Any = None) -> Any:
        return dig(self._data, dotted, default)

    def as_dict(self) -> dict:
        return deep_merge({}, self._data)

    @property
    def channel(self) -> str:
        return self._data["channel"]

    @property
    def identity(self) -> dict:
        return self._data["identity"]

    @property
    def video(self) -> dict:
        return self._data["video"]

    @property
    def audio(self) -> dict:
        return self._data["audio"]

    def engine_allowed(self, engine_id: str) -> bool:
        allow = self._data["engines"]["allow"]
        deny = self._data["engines"]["deny"]
        if engine_id in deny:
            return False
        return engine_id in allow

    def engine_preference(self, engine_id: str) -> float:
        return float(self._data["engines"]["preferences"].get(engine_id, 0.5))

    def engine_root(self, engine_id: str) -> str | None:
        roots = self._data["engines"]["roots"]
        value = roots.get(engine_id)
        if value:
            return str(value)
        env_var = f"R2V_{engine_id.upper()}_ROOT"
        return os.environ.get(env_var) or None


def _check(data: dict) -> None:
    video = data["video"]
    if video["width"] % 2 or video["height"] % 2:
        raise ConfigError(
            f"video.width and video.height must be even for yuv420p "
            f"(got {video['width']}x{video['height']})"
        )
    if not 1 <= int(video["fps"]) <= 120:
        raise ConfigError(f"video.fps={video['fps']} is outside 1..120")
    if data["direction"]["min_scene_s"] > data["direction"]["max_scene_s"]:
        raise ConfigError("direction.min_scene_s is greater than direction.max_scene_s")
    identity = data["identity"]
    for key in ("ground", "ink", "accent"):
        value = identity.get(key, "")
        if not (isinstance(value, str) and value.startswith("#") and len(value) == 7):
            raise ConfigError(f"identity.{key} must be a #RRGGBB colour, got {value!r}")
    if data["audio"]["provider"] == "":
        raise ConfigError("audio.provider is empty; use 'silent' if you have no voice")
