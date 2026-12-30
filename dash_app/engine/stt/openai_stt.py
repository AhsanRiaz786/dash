"""OpenAI speech to text. It wants its sound at 24 kHz."""

from __future__ import annotations

import base64
import json
from typing import Any, List

import numpy as np

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors, vocabulary
from dash_app.engine.stt.base import (SocketSTT, cap_terms, check_key, http_json, pcm16,
                                      resample_16k_to_24k, strip_v1)

_LABEL = "OpenAI"
_NOTHING = "input_audio_buffer_commit_empty"   # nobody spoke since the last text, so nothing is wrong
_KINDS = {"invalid_api_key": 401, "insufficient_quota": 429, "rate_limit_exceeded": 429, "model_not_found": 404}


class OpenAISTT(SocketSTT):
    label = _LABEL

    def __init__(self, *args: Any, **more: Any) -> None:
        super().__init__(*args, **more)
        self._partial = ""

    def _address(self) -> str:
        return f"{strip_v1(to_ws(self._url))}/v1/realtime?intent=transcription"

    def _session(self) -> dict:
        spoken: dict = {"model": self._model or "gpt-live-transcribe", "delay": "minimal"}
        terms = cap_terms(self._terms, most=25)
        if terms:
            spoken.update(prompt=vocabulary.sentence(terms), keywords=terms)
        if self._language:
            spoken["languages"] = [self._language]
        return {"type": "session.update", "session": {"type": "transcription", "audio": {"input": {
            "format": {"type": "audio/pcm", "rate": 24000}, "transcription": spoken, "turn_detection": None}}}}

    def _greet(self, ws: Any) -> None:
        self._partial = ""
        ws.send(json.dumps(self._session()))

    def _tell_terms(self) -> Any:
        return self._session()

    def _pack(self, block: np.ndarray) -> Any:
        return {"type": "input_audio_buffer.append",
                "audio": base64.b64encode(pcm16(resample_16k_to_24k(block))).decode("ascii")}

    def _end(self) -> Any:
        return {"type": "input_audio_buffer.commit"}

    def _read(self, message: dict) -> None:
        kind = str(message.get("type", ""))
        if kind == "conversation.item.input_audio_transcription.delta":
            self._partial += str(message.get("delta", ""))
            self._tell("interim", self._partial.strip())
        elif kind == "conversation.item.input_audio_transcription.completed":
            text, self._partial = str(message.get("transcript", "")).strip() or self._partial.strip(), ""
            self._tell("final", text)
        elif kind in ("conversation.item.input_audio_transcription.failed", "error"):
            error = message.get("error") if isinstance(message.get("error"), dict) else {}
            code = str(error.get("code") or error.get("type") or "")
            if code != _NOTHING:
                self._fault(_KINDS.get(code, 500), str(error.get("message", "")))


def test_key(url: str, key: str, timeout: int = 12) -> List[str]:
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/models", {"Authorization": f"Bearer {key}"}, _LABEL, timeout=timeout)
    return ["gpt-live-transcribe", "gpt-transcribe"]
