"""Configuration: a flat dataclass persisted as JSON in the platform config dir."""

from __future__ import annotations

import dataclasses
import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import platformdirs

APP_NAME = "typeless"

ENV_KEYS = {"groq": "GROQ_API_KEY", "openai": "OPENAI_API_KEY"}


def resolve_api_key(provider: str, configured: str = "") -> str:
    if configured:
        return configured
    env_name = ENV_KEYS.get(provider, "")
    value = os.environ.get(env_name, "") if env_name else ""
    return value or os.environ.get("TYPELESS_API_KEY", "")


@dataclass
class Config:
    # Speech-to-text provider: "groq", "openai", "local", or "custom"
    provider: str = "groq"
    model: str = ""  # empty = provider default
    api_key: str = ""  # empty = read from env (GROQ_API_KEY / OPENAI_API_KEY / TYPELESS_API_KEY)
    base_url: str = ""  # only for provider "custom" (any OpenAI-compatible server)
    language: str = ""  # ISO code like "en"; empty = auto-detect
    prompt: str = ""  # extra context given to the model (names, jargon, style)
    vocabulary: list[str] = field(default_factory=list)
    replacements: dict[str, str] = field(default_factory=dict)

    hotkey: str = "ctrl+shift+space"
    hotkey_mode: str = "toggle"  # "toggle" = tap to start/stop, "hold" = push-to-talk
    injection: str = "paste"  # "paste" (fast, reliable) or "type" (per-character)
    restore_clipboard: bool = True
    append_space: bool = True

    # Optional LLM pass that removes filler words and applies self-corrections
    cleanup: bool = False
    cleanup_provider: str = ""  # empty = same as provider
    cleanup_model: str = ""

    sounds: bool = True
    audio_device: int | str | None = None
    sample_rate: int = 16000
    max_seconds: int = 120
    min_seconds: float = 0.3
    silence_peak: int = 500  # int16 peak below this counts as silence

    local_device: str = "auto"
    local_compute_type: str = "default"

    def resolve_api_key(self) -> str:
        return resolve_api_key(self.provider, self.api_key)


def config_path() -> Path:
    return Path(platformdirs.user_config_dir(APP_NAME)) / "config.json"


def load_config(path: Path | None = None) -> Config:
    p = path or config_path()
    if not p.exists():
        return Config()
    data = json.loads(p.read_text(encoding="utf-8"))
    known = {f.name for f in dataclasses.fields(Config)}
    return Config(**{k: v for k, v in data.items() if k in known})


def save_config(cfg: Config, path: Path | None = None) -> Path:
    p = path or config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(dataclasses.asdict(cfg), indent=2) + "\n", encoding="utf-8")
    return p


def set_value(cfg: Config, key: str, raw: str) -> None:
    """Set a config field from a CLI string; JSON values are parsed, others stay strings."""
    known = {f.name for f in dataclasses.fields(Config)}
    if key not in known:
        raise KeyError(f"unknown config key {key!r}; valid keys: {', '.join(sorted(known))}")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        value = raw
    setattr(cfg, key, value)
