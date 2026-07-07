from typeless import cleanup as cleanup_mod
from typeless.cleanup import cleanup_text
from typeless.config import Config


class FakeResponse:
    def __init__(self, content):
        self._content = content

    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}


def test_cleanup_success(monkeypatch):
    calls = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        calls.update(url=url, headers=headers, json=json)
        return FakeResponse("Meet at 6.")

    monkeypatch.setattr(cleanup_mod.requests, "post", fake_post)
    cfg = Config(provider="groq", api_key="k", cleanup=True)
    out = cleanup_text("meet at 5 no wait 6", cfg)
    assert out == "Meet at 6."
    assert calls["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert calls["json"]["model"] == "llama-3.3-70b-versatile"
    assert calls["json"]["messages"][1]["content"] == "meet at 5 no wait 6"


def test_cleanup_failure_returns_original(monkeypatch):
    def fake_post(*args, **kwargs):
        raise OSError("network down")

    monkeypatch.setattr(cleanup_mod.requests, "post", fake_post)
    cfg = Config(provider="groq", api_key="k")
    assert cleanup_text("raw words", cfg) == "raw words"


def test_cleanup_skipped_for_local_provider():
    cfg = Config(provider="local")
    assert cleanup_text("raw words", cfg) == "raw words"


def test_cleanup_provider_override(monkeypatch):
    calls = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        calls.update(url=url, headers=headers)
        return FakeResponse("cleaned")

    monkeypatch.setattr(cleanup_mod.requests, "post", fake_post)
    monkeypatch.setenv("GROQ_API_KEY", "groq-env-key")
    cfg = Config(provider="local", cleanup_provider="groq")
    assert cleanup_text("raw", cfg) == "cleaned"
    assert calls["headers"]["Authorization"] == "Bearer groq-env-key"
