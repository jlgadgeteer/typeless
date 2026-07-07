import pytest

from typeless.config import Config
from typeless.providers import DEFAULT_MODELS, TranscriptionError, create_transcriber
from typeless.providers import cloud


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload or {}
        self.text = text

    def json(self):
        return self._payload


@pytest.fixture
def no_env_keys(monkeypatch):
    for name in ("GROQ_API_KEY", "OPENAI_API_KEY", "TYPELESS_API_KEY"):
        monkeypatch.delenv(name, raising=False)


def capture_post(monkeypatch, response):
    calls = {}

    def fake_post(url, headers=None, data=None, files=None, timeout=None, json=None):
        calls.update(url=url, headers=headers, data=data, files=files, timeout=timeout)
        return response

    monkeypatch.setattr(cloud.requests, "post", fake_post)
    return calls


def test_groq_request_shape(monkeypatch, no_env_keys):
    calls = capture_post(monkeypatch, FakeResponse(payload={"text": " hi there "}))
    t = create_transcriber(Config(provider="groq", api_key="k"))
    out = t.transcribe(b"RIFFxxxx", language="en", prompt="Vocabulary: Groq.")
    assert out == "hi there"
    assert calls["url"] == "https://api.groq.com/openai/v1/audio/transcriptions"
    assert calls["headers"]["Authorization"] == "Bearer k"
    assert calls["data"]["model"] == DEFAULT_MODELS["groq"]
    assert calls["data"]["language"] == "en"
    assert calls["data"]["prompt"] == "Vocabulary: Groq."
    assert calls["files"]["file"][0] == "audio.wav"


def test_openai_default_model(no_env_keys):
    t = create_transcriber(Config(provider="openai", api_key="k"))
    assert t.model == "gpt-4o-transcribe"
    assert t.base_url.startswith("https://api.openai.com")


def test_model_override(no_env_keys):
    t = create_transcriber(Config(provider="groq", api_key="k", model="whisper-large-v3-turbo"))
    assert t.model == "whisper-large-v3-turbo"


def test_missing_key_raises_with_signup_url(no_env_keys):
    with pytest.raises(TranscriptionError, match="console.groq.com"):
        create_transcriber(Config(provider="groq"))


def test_custom_requires_base_url(no_env_keys):
    with pytest.raises(TranscriptionError, match="base_url"):
        create_transcriber(Config(provider="custom"))
    t = create_transcriber(Config(provider="custom", base_url="http://localhost:8000/v1/"))
    assert t.base_url == "http://localhost:8000/v1"


def test_unknown_provider(no_env_keys):
    with pytest.raises(TranscriptionError, match="unknown provider"):
        create_transcriber(Config(provider="whisperx"))


def test_http_error_includes_hint(monkeypatch, no_env_keys):
    capture_post(monkeypatch, FakeResponse(status_code=401, text="nope"))
    t = create_transcriber(Config(provider="groq", api_key="bad"))
    with pytest.raises(TranscriptionError, match="API key"):
        t.transcribe(b"RIFF")


def test_local_without_faster_whisper(no_env_keys):
    pytest.importorskip("importlib")
    try:
        import faster_whisper  # noqa: F401

        pytest.skip("faster-whisper installed; error path not reachable")
    except ImportError:
        pass
    with pytest.raises(TranscriptionError, match="typeless\\[local\\]"):
        create_transcriber(Config(provider="local"))
