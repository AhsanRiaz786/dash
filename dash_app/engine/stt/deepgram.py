"""Deepgram speech to text. Its Flux models notice by themselves when somebody is done speaking."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple
from urllib.parse import urlencode

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import SocketSTT, cap_terms, check_key, http_json

_LABEL = "Deepgram"


class DeepgramSTT(SocketSTT):
    label = _LABEL
    chunk = int(RATE * 0.08)

    def __init__(self, *args: Any, **more: Any) -> None:
        super().__init__(*args, **more)
        self._model = self._model or "flux-general-en"
        if self._model == "flux-general-en" and self._language != "en":
            self._model = "flux-general-multi"
        self.turns = self._model.startswith("flux")
        if not self.turns:
            self.alive = ({"type": "KeepAlive"}, 5.0)
        self._said = ""

    def _address(self) -> str:
        self._said = ""
        query: List[Tuple[str, str]] = [("model", self._model), ("encoding", "linear16"), ("sample_rate", str(RATE))]
        if self.turns:
            query += [("eot_threshold", "0.75"), ("eot_timeout_ms", "3000")]
            if "multi" in self._model and self._language:
                query.append(("language_hint", self._language))
        else:
            query += [("smart_format", "true"), ("interim_results", "true"), ("endpointing", "300"),
                      ("utterance_end_ms", "1000"), ("vad_events", "true"), ("language", self._language or "multi")]
        query += [("keyterm", term) for term in cap_terms(self._terms, most=50, room=800)]
        return f"{to_ws(self._url)}/v{2 if self.turns else 1}/listen?{urlencode(query)}"

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Token {self._key}"}

    def _end(self) -> Any:
        return {"type": "ForceEndTurn" if self.turns else "Finalize"}

    def _bye(self) -> Any:
        return {"type": "CloseStream"}

    def _tell_terms(self) -> Any:
        return {"type": "Configure", "keyterms": cap_terms(self._terms, most=50, room=800)} if self.turns else None

    def _read(self, message: dict) -> None:
        kind = str(message.get("type", ""))
        if kind == "TurnInfo":
            event, text = message.get("event"), str(message.get("transcript", "")).strip()
            if event == "StartOfTurn":
                self._tell("speech_start")
            elif event == "EndOfTurn":
                self._tell("final", text, message.get("trigger") != "manual")
            else:
                self._tell("interim", text)
        elif kind == "SpeechStarted":
            self._tell("speech_start")
        elif kind == "Results":
            ways = (message.get("channel") or {}).get("alternatives") or [{}]
            text = f"{self._said} {str(ways[0].get('transcript', '')).strip()}".strip()
            if not message.get("is_final"):
                self._tell("interim", text)
            elif message.get("speech_final") or message.get("from_finalize"):
                self._done(text)
            else:
                self._said = text
                self._tell("interim", text)
        elif kind == "UtteranceEnd":
            self._done(self._said)
        elif kind == "Error":
            self._fault(500, str(message.get("description") or ""))

    def _done(self, text: str) -> None:
        self._said = ""
        self._tell("final", text)


def test_key(url: str, key: str, timeout: int = 12) -> List[str]:
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/v1/auth/token", {"Authorization": f"Token {key}"}, _LABEL, timeout=timeout)
    return ["flux-general-en", "flux-general-multi", "nova-3"]
