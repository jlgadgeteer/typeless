"""Fully offline transcription via faster-whisper (optional dependency)."""

from __future__ import annotations

import io

from .base import Transcriber, TranscriptionError


class LocalWhisperTranscriber(Transcriber):
    name = "local"

    def __init__(self, model: str, device: str = "auto", compute_type: str = "default"):
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise TranscriptionError(
                'faster-whisper is not installed; run: pip install "typeless[local]"'
            ) from exc
        self.model_name = model
        self._model = WhisperModel(model, device=device, compute_type=compute_type)

    def transcribe(
        self,
        audio: bytes,
        filename: str = "audio.wav",
        language: str = "",
        prompt: str = "",
    ) -> str:
        segments, _info = self._model.transcribe(
            io.BytesIO(audio),
            language=language or None,
            initial_prompt=prompt or None,
            vad_filter=True,
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
