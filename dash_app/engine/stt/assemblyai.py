"""AssemblyAI speech to text."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple
from urllib.parse import urlencode

from dash_app.core.address import host, sound, to_ws
from dash_app.engine import errors
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import SocketSTT, cap_terms, check_key, http_json

_LABEL = "AssemblyAI"
_MODEL = "assemblyai-stt-3-7-realtime-agent"
_REST = {"streaming.assemblyai.com": "https://api.assemblyai.com", "streaming.eu.assemblyai.com": "https://api.eu.assemblyai.com"}


class AssemblyAISTT(SocketSTT):
    label = _LABEL
    turns = True
    chunk = int(RATE * 0.064)

    def _address(self) -> str:
        query: List[Tuple[str, str]] = [
            ("sample_rate", str(RATE)), ("encoding", "pcm_s16le"), ("speech_model", self._model or _MODEL),
            ("mode", "min_latency"), ("include_partial_turns", "true")]
        if self._language:
            query.append(("language_codes", json.dumps([self._language])))
        terms = cap_terms(self._terms)
        if terms:
            query.append(("keyterms_prompt", json.dumps(terms)))
        return f"{to_ws(self._url)}/v3/ws?{urlencode(query)}"

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": self._key}  # without "Bearer"

    def _end(self) -> Any:
        return {"type": "ForceEndpoint"}

    def _bye(self) -> Any:
        return {"type": "Terminate"}

    def _tell_terms(self) -> Any:
        return {"type": "UpdateConfiguration", "keyterms_prompt": cap_terms(self._terms)}

    def _read(self, message: dict) -> None:
        kind = str(message.get("type", ""))
        if kind == "SpeechStarted":
            self._tell("speech_start")
        elif kind == "Turn":
            # The end can come twice, first without its full stops and capitals.
            ended = message.get("end_of_turn") and message.get("turn_is_formatted", True)
            self._tell("final" if ended else "interim", str(message.get("transcript", "")).strip(), bool(ended))
        elif kind == "Error":
            said = str(message.get("error") or "")
            low = said.lower()
            self._fault(401 if "auth" in low or "api key" in low else 429 if "credit" in low or "balance" in low
                        or "too many" in low else 500, said)


def test_key(url: str, key: str, timeout: int = 12) -> List[str]:
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    base = _REST.get(host(url), url.rstrip("/"))
    http_json("GET", f"{base}/v2/transcript?limit=1", {"Authorization": key}, _LABEL, timeout=timeout)
    return [_MODEL, "assemblyai-stt-3-7-realtime", "universal-3-6-pro"]
