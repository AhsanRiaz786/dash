"""Mistral speech to text."""

from __future__ import annotations

import base64
import json
from typing import Any, List
from urllib.parse import urlencode

import numpy as np

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import SocketSTT, cap_terms, check_key, http_json, pcm16, strip_v1

_LABEL = "Mistral"
_MODEL = "voxtral-mini-transcribe-realtime-3"


class MistralSTT(SocketSTT):
    label = _LABEL
    turns = True

    def __init__(self, *args: Any, **more: Any) -> None:
        super().__init__(*args, **more)
        self._partial = ""

    def _address(self) -> str:
        return f"{strip_v1(to_ws(self._url))}/v1/audio/transcriptions/realtime?{urlencode({'model': self._model or _MODEL})}"

    def _greet(self, ws: Any) -> None:
        self._partial = ""
        self._expect(ws, lambda message: message.get("type") == "session.created")
        session: dict = {"audio_format": {"encoding": "pcm_s16le", "sample_rate": RATE},
                         "target_streaming_delay_ms": 240, "turn_detection": {}}
        terms = cap_terms(self._terms, most=30)
        if terms:
            session["context_bias"] = terms
        if self._language:
            session["language"] = self._language
        ws.send(json.dumps({"type": "session.update", "session": session}))

    def _pack(self, block: np.ndarray) -> Any:
        return {"type": "input_audio.append", "audio": base64.b64encode(pcm16(block)).decode("ascii")}

    def _end(self) -> Any:
        return {"type": "input_audio.flush_now"}

    def _bye(self) -> Any:
        return {"type": "input_audio.end"}

    def _read(self, message: dict) -> None:
        kind = str(message.get("type", ""))
        if kind == "transcription.text.delta":
            self._partial += str(message.get("text") or message.get("delta") or "")
            self._tell("interim", self._partial.strip())
        elif kind in ("turn.end", "transcription.flush_done", "transcription.done"):
            text, self._partial = str(message.get("text") or "").strip() or self._partial.strip(), ""
            self._tell("final", text, kind == "turn.end")
        elif kind == "error":
            error = message.get("error")
            code = error.get("code") if isinstance(error, dict) else None
            self._fault(code if isinstance(code, int) and 400 <= code < 600 else 500,
                        str(error.get("message", "")) if isinstance(error, dict) else str(error or ""))


def test_key(url: str, key: str, timeout: int = 12) -> List[str]:
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/models", {"Authorization": f"Bearer {key}"}, _LABEL, timeout=timeout)
    return [_MODEL]
