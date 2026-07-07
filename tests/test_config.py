import json

import pytest

from typeless.config import Config, load_config, resolve_api_key, save_config, set_value


def test_roundtrip(tmp_path):
    cfg = Config(provider="openai", hotkey="ctrl+alt+d", vocabulary=["Kubernetes"])
    path = tmp_path / "config.json"
    save_config(cfg, path)
    loaded = load_config(path)
    assert loaded == cfg


def test_missing_file_returns_defaults(tmp_path):
    cfg = load_config(tmp_path / "nope.json")
    assert cfg == Config()


def test_unknown_keys_ignored(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"provider": "groq", "bogus": 1}))
    assert load_config(path).provider == "groq"


def test_resolve_api_key_prefers_configured(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "env-key")
    assert resolve_api_key("groq", "explicit") == "explicit"
    assert resolve_api_key("groq") == "env-key"


def test_resolve_api_key_generic_fallback(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("TYPELESS_API_KEY", "generic")
    assert resolve_api_key("groq") == "generic"
    assert resolve_api_key("custom") == "generic"


def test_set_value_parses_json_scalars():
    cfg = Config()
    set_value(cfg, "cleanup", "true")
    set_value(cfg, "max_seconds", "60")
    set_value(cfg, "vocabulary", '["PostHog", "Groq"]')
    set_value(cfg, "hotkey", "ctrl+alt+space")
    assert cfg.cleanup is True
    assert cfg.max_seconds == 60
    assert cfg.vocabulary == ["PostHog", "Groq"]
    assert cfg.hotkey == "ctrl+alt+space"


def test_set_value_unknown_key():
    with pytest.raises(KeyError):
        set_value(Config(), "nope", "1")
