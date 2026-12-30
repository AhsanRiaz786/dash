"""ElevenLabs speech to text."""

from __future__ import annotations

import base64
from typing import Any, Dict, List, Tuple
from urllib.parse import urlencode

import numpy as np

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import SocketSTT, cap_terms, check_key, http_json, pcm16

_LABEL = "ElevenLabs"
_HARMLESS = ("commit_throttled", "insufficient_audio_activity")   # hardly anything was said since the last text
_FAULTS = {"auth_error": 401, "unaccepted_terms": 401, "quota_exceeded": 429, "rate_limited": 429,
           "resource_exhausted": 429, "invalid_request": 400}


class ElevenLabsSTT(SocketSTT):
    label = _LABEL

    def __init__(self, *args: Any, **more: Any) -> None:
        super().__init__(*args, **more)
        self._model = self._model or "scribe_v3_live"
        self.turns = "v3" in self._model

    def _address(self) -> str:
        query: List[Tuple[str, str]] = [
            ("model_id", self._model), ("audio_format", "pcm_16000"), ("no_verbatim", "true"),
            ("filter_background_audio", "true"), ("keepalive_interval_ms", "5000")]
        query += [("commit_strategy", "turn_prediction"), ("end_of_turn_threshold", "0.88"),
                  ("end_of_turn_silence_ms", "450")] if self.turns else \
            [("commit_strategy", "vad"), ("vad_silence_threshold_secs", "0.7")]
        query.append(("language_code", self._language) if self._language else ("multilang_mode", "true"))
        query += [("keyterms", term) for term in cap_terms(self._terms)]
        return f"{to_ws(self._url)}/v1/speech-to-text/realtime?{urlencode(query)}"

    def _headers(self) -> Dict[str, str]:
        return {"xi-api-key": self._key}

    def _piece(self, data: str, last: bool) -> dict:
        return {"message_type": "input_audio_chunk", "audio_base_64": data, "commit": last, "sample_rate": RATE}

    def _pack(self, block: np.ndarray) -> Any:
        return self._piece(base64.b64encode(pcm16(block)).decode("ascii"), False)

    def _end(self) -> Any:
        return self._piece("", True)

    def _read(self, message: dict) -> None:
        kind = str(message.get("message_type") or message.get("type") or "")
        text = str(message.get("text", "")).strip()
        if kind == "partial_transcript":
            self._tell("interim", text)
        elif kind == "committed_transcript":
            self._tell("final", text, self.turns)
        elif kind not in _HARMLESS and (kind in _FAULTS or "error" in kind or message.get("error")):
            self._fault(_FAULTS.get(kind, 500), str(message.get("error") or message.get("message") or ""))


def test_key(url: str, key: str, timeout: int = 12) -> List[str]:
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/v1/user", {"xi-api-key": key}, _LABEL, timeout=timeout)
    return ["scribe_v3_live", "scribe_v2_realtime"]
