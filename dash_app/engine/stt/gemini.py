"""Google Gemini speech to text."""

from __future__ import annotations

import base64
import json
import time
from typing import Any, Dict, List

import numpy as np

from dash_app.core.address import to_ws
from dash_app.engine import providers
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import SocketSTT, cap_terms, origin_of, pcm16

_LABEL = "Gemini"
_MODEL = "gemini-transcribe-live-1"
_TIRED, _WORN = 480.0, 570.0   # Google closes the line after ten minutes. In between, a pause is a good moment.
_IDLE = 100.0                  # and after two minutes without sound


class GeminiSTT(SocketSTT):
    label = _LABEL
    where = "Settings, AI account."

    def __init__(self, *args: Any, **more: Any) -> None:
        super().__init__(*args, **more)
        self._partial, self._opened, self._fed = "", 0.0, 0.0

    def _address(self) -> str:
        return f"{origin_of(to_ws(self._url))}/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"

    def _headers(self) -> Dict[str, str]:
        return {"x-goog-api-key": self._key}

    def _greet(self, ws: Any) -> None:
        # Word for word: the other way repeats everything since the beginning with each text.
        spoken: dict = {"mode": "VERBATIM"}
        terms = cap_terms(self._terms)
        if terms:
            spoken["customVocabulary"] = terms
        if self._language:
            spoken["languageCodes"] = [self._language]
        ws.send(json.dumps({"setup": {"model": f"models/{(self._model or _MODEL).removeprefix('models/')}",
                                      "generationConfig": {"responseModalities": ["TEXT"]},
                                      "inputAudioTranscription": spoken}}))
        self._expect(ws, lambda message: "setupComplete" in message)
        self._partial = ""
        self._opened = self._fed = time.monotonic()

    def _pack(self, block: np.ndarray) -> Any:
        self._fed = time.monotonic()
        return {"realtimeInput": {"audio": {"data": base64.b64encode(pcm16(block)).decode("ascii"),
                                            "mimeType": f"audio/pcm;rate={RATE}"}}}

    def _end(self) -> Any:
        return {"realtimeInput": {"audioStreamEnd": True}}

    def _worn(self) -> bool:
        now = time.monotonic()
        age = now - self._opened
        return age > _WORN or age > _TIRED and not self._partial or now - self._fed > _IDLE

    def _read(self, message: dict) -> None:
        if message.get("error"):
            error = message["error"]
            code = error.get("code") if isinstance(error, dict) else None
            self._fault(code if isinstance(code, int) else 500,
                        str(error.get("message", "")) if isinstance(error, dict) else str(error))
        content = message.get("serverContent")
        if not isinstance(content, dict):
            return
        partial, final = content.get("interimInputTranscription"), content.get("inputTranscription")
        if isinstance(partial, dict):
            self._partial = str(partial.get("text", "")).strip()
            self._tell("interim", self._partial)
        if isinstance(final, dict) and str(final.get("text", "")).strip():
            self._partial = ""
            self._tell("final", str(final["text"]).strip())


def test_key(url: str, key: str, timeout: int = 12) -> List[str]:
    return providers.models("gemini", url, key, timeout=timeout)
