import io
import wave
from array import array

from typeless.audio import duration_seconds, encode_wav, peak


def test_encode_wav_roundtrip():
    pcm = array("h", range(-100, 100)).tobytes()
    data = encode_wav(pcm, 16000)
    with wave.open(io.BytesIO(data)) as w:
        assert w.getnchannels() == 1
        assert w.getsampwidth() == 2
        assert w.getframerate() == 16000
        assert w.readframes(w.getnframes()) == pcm


def test_peak():
    assert peak(b"") == 0
    assert peak(array("h", [0, 1000, -2000, 5]).tobytes()) == 2000


def test_duration_seconds():
    pcm = b"\x00\x00" * 16000
    assert duration_seconds(pcm, 16000) == 1.0
