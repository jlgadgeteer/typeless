import math
from array import array

from typeless.app import IDLE, TypelessApp
from typeless.config import Config


class FakeTranscriber:
    def __init__(self, text="  hello world  "):
        self.text = text
        self.calls = []

    def transcribe(self, audio, filename="audio.wav", language="", prompt=""):
        self.calls.append({"language": language, "prompt": prompt, "bytes": len(audio)})
        return self.text


class FakeInjector:
    def __init__(self):
        self.texts = []

    def inject(self, text):
        self.texts.append(text)


def loud_pcm(seconds=1.0, samplerate=16000):
    n = int(seconds * samplerate)
    return array("h", (int(20000 * math.sin(i / 10)) for i in range(n))).tobytes()


def make_app(**cfg_kwargs):
    cfg = Config(sounds=False, **cfg_kwargs)
    app = TypelessApp(cfg)
    app._transcriber = FakeTranscriber()
    app.injector = FakeInjector()
    return app


def test_process_transcribes_and_injects():
    app = make_app(vocabulary=["Groq"], language="en")
    app._process(loud_pcm())
    assert app.injector.texts == ["hello world "]
    assert app._transcriber.calls[0]["language"] == "en"
    assert app._transcriber.calls[0]["prompt"] == "Vocabulary: Groq."
    assert app.state == IDLE


def test_process_skips_silence():
    app = make_app()
    app._process(b"\x00\x00" * 16000)
    assert app.injector.texts == []
    assert app._transcriber.calls == []
    assert app.state == IDLE


def test_process_skips_too_short():
    app = make_app()
    app._process(loud_pcm(seconds=0.1))
    assert app.injector.texts == []


def test_process_survives_transcriber_error():
    app = make_app()

    class Boom:
        def transcribe(self, *a, **k):
            raise RuntimeError("provider down")

    app._transcriber = Boom()
    app._process(loud_pcm())
    assert app.injector.texts == []
    assert app.state == IDLE


def test_replacements_applied():
    app = make_app(replacements={"hello": "howdy"})
    app._process(loud_pcm())
    assert app.injector.texts == ["howdy world "]
