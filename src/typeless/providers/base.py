from __future__ import annotations

from abc import ABC, abstractmethod


class TranscriptionError(RuntimeError):
    pass


class Transcriber(ABC):
    name = "base"

    @abstractmethod
    def transcribe(
        self,
        audio: bytes,
        filename: str = "audio.wav",
        language: str = "",
        prompt: str = "",
    ) -> str: ...
