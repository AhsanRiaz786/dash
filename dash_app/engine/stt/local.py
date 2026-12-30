"""Thin LiveSTT wrapper around the on-device faster-whisper transcriber."""

from __future__ import annotations

import numpy as np

from dash_app.engine.stt.base import LiveSTT, OnEvent, TranscriptEvent
from dash_app.engine.transcribe import Transcriber


class LocalSTT(LiveSTT):
    """Keeps the local transcriber behind the same interface as cloud engines."""

    streaming = False

    def __init__(self, transcriber: Transcriber) -> None:
        self._transcriber = transcriber
        self._on_event: OnEvent = lambda _event: None

    def start(self, on_event: OnEvent) -> None:
        self._on_event = on_event

    def feed(self, block: np.ndarray) -> None:
        _ = block

    def transcribe(self, audio: np.ndarray, strictness: int = 50) -> str:
        text = self._transcriber.text(audio, strictness)
        if text:
            self._on_event(TranscriptEvent("final", text, turn_end=False))
        return text

    def stop(self) -> None:
        self._on_event = lambda _event: None
