"""Deepgram Flux (v2) and Nova-3 (v1) binary WebSocket and batch STT."""

from __future__ import annotations

import json
import queue
import threading
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlencode

import numpy as np
import requests
from websockets.exceptions import ConnectionClosed, WebSocketException

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors, providers
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import (ChunkBuffer, LiveSTT, OnEvent, TranscriptEvent,
                                      cap_keyterms, check_key, clean_transcript, http_json,
                                      open_ws, pcm16, safe_close, wav_bytes)

_LABEL = "Deepgram"
_CHUNK_SAMPLES = int(RATE * 0.08)  # 80 ms binary frames


class DeepgramSTT(LiveSTT):
    """Streams raw binary PCM16 frames to Deepgram Flux or Nova-3."""

    streaming = True

    def __init__(self, url: str, model: str, key: str, *, language: str = "en",
                 eager: bool = True) -> None:
        self._url = url.rstrip("/")
        self._model = model or "flux-general-en"
        self._flux = self._model.lower().startswith("flux")
        self._key = key
        self._language = language
        self._eager = eager
        self._on_event: OnEvent = lambda _event: None
        self._send_q: "queue.Queue[object]" = queue.Queue(maxsize=256)
        self._chunks = ChunkBuffer(_CHUNK_SAMPLES)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._ws = None
        self._ws_lock = threading.Lock()
        self._pending_final = ""

    def _ws_url(self) -> str:
        base = to_ws(self._url).rstrip("/")
        if self._flux:
            params: List[Tuple[str, str]] = [
                ("model", self._model),
                ("encoding", "linear16"),
                ("sample_rate", str(RATE)),
                ("eot_threshold", "0.75"),
                ("eot_timeout_ms", "3000"),
            ]
            if self._eager:
                params.append(("eager_eot_threshold", "0.5"))
            if "multi" in self._model.lower() and self._language and self._language.lower() != "auto":
                params.append(("language_hint", self._language))
            for term in cap_keyterms(max_terms=50, max_chars=800):
                params.append(("keyterm", term))
            return f"{base}/v2/listen?{urlencode(params)}"
        params = [
            ("model", self._model),
            ("encoding", "linear16"),
            ("sample_rate", str(RATE)),
            ("smart_format", "true"),
            ("interim_results", "true"),
            ("endpointing", "300"),
            ("utterance_end_ms", "1000"),
            ("vad_events", "true"),
            ("language", self._language if self._language and self._language.lower() != "auto" else "multi"),
        ]
        for term in cap_keyterms(max_terms=50, max_chars=800):
            params.append(("keyterm", term))
        return f"{base}/v1/listen?{urlencode(params)}"

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Token {self._key}"}

    def start(self, on_event: OnEvent) -> None:
        check_key(self._key, _LABEL)
        if not to_ws(self._url):
            raise errors.wrong_address()
        self._on_event = on_event
        self._stop.clear()
        ws = open_ws(self._ws_url(), self._headers(), _LABEL)
        with self._ws_lock:
            self._ws = ws
        self._thread = threading.Thread(target=self._run, name="stt-deepgram", daemon=True)
        self._thread.start()

    def _enqueue(self, payload: object) -> None:
        if self._stop.is_set():
            return
        try:
            self._send_q.put_nowait(payload)
        except queue.Full:
            try:
                self._send_q.get_nowait()
            except queue.Empty:
                pass
            try:
                self._send_q.put_nowait(payload)
            except queue.Full:
                pass

    def feed(self, block: np.ndarray) -> None:
        for chunk in self._chunks.push(block):
            frame = pcm16(chunk)
            if frame:
                self._enqueue(frame)

    def flush(self) -> None:
        tail = self._chunks.drain()
        if tail is not None:
            frame = pcm16(tail)
            if frame:
                self._enqueue(frame)
        self._enqueue(json.dumps({"type": "ForceEndTurn" if self._flux else "Finalize"}))

    def _handle(self, raw: object) -> None:
        if not isinstance(raw, str):
            return
        try:
            msg = json.loads(raw)
        except ValueError:
            return
        if not isinstance(msg, dict):
            return
        kind = str(msg.get("type", ""))
        if kind == "Error" or msg.get("err_msg"):
            detail = str(msg.get("description") or msg.get("err_msg") or msg.get("message") or "")
            self._on_event(TranscriptEvent("error", error=errors.from_status(_LABEL, 500, detail)))
            return
        if kind == "TurnInfo":
            event = str(msg.get("event", ""))
            transcript = str(msg.get("transcript", "")).strip()
            if event == "StartOfTurn":
                self._on_event(TranscriptEvent("speech_start"))
            elif event == "Update" and transcript:
                self._on_event(TranscriptEvent("interim", transcript))
            elif event == "EagerEndOfTurn":
                cleaned = clean_transcript(transcript, self._language)
                if cleaned:
                    self._on_event(TranscriptEvent("eager", cleaned))
            elif event == "TurnResumed":
                self._on_event(TranscriptEvent("resumed"))
            elif event == "EndOfTurn":
                cleaned = clean_transcript(transcript, self._language)
                if cleaned:
                    self._on_event(TranscriptEvent("final", cleaned, turn_end=True))
            return
        if kind == "SpeechStarted":
            self._on_event(TranscriptEvent("speech_start"))
            return
        if kind == "Results":
            alts = (msg.get("channel") or {}).get("alternatives") or []
            transcript = str(alts[0].get("transcript", "")).strip() if alts and isinstance(alts[0], dict) else ""
            is_final = bool(msg.get("is_final"))
            speech_final = bool(msg.get("speech_final"))
            if not is_final:
                if transcript:
                    shown = f"{self._pending_final} {transcript}".strip()
                    self._on_event(TranscriptEvent("interim", shown))
            else:
                if transcript:
                    self._pending_final = f"{self._pending_final} {transcript}".strip()
                if speech_final and self._pending_final:
                    cleaned = clean_transcript(self._pending_final, self._language)
                    self._pending_final = ""
                    if cleaned:
                        self._on_event(TranscriptEvent("final", cleaned, turn_end=True))
                elif self._pending_final:
                    self._on_event(TranscriptEvent("interim", self._pending_final))
            return
        if kind == "UtteranceEnd" and self._pending_final:
            cleaned = clean_transcript(self._pending_final, self._language)
            self._pending_final = ""
            if cleaned:
                self._on_event(TranscriptEvent("final", cleaned, turn_end=True))

    def _sender(self, ws, done: threading.Event) -> None:
        last_sent = time.monotonic()
        while not self._stop.is_set() and not done.is_set():
            try:
                msg = self._send_q.get(timeout=0.2)
            except queue.Empty:
                if not self._flux and time.monotonic() - last_sent >= 8.0:
                    try:
                        ws.send(json.dumps({"type": "KeepAlive"}))
                        last_sent = time.monotonic()
                    except Exception:
                        return
                continue
            if msg is None:
                return
            try:
                ws.send(msg)
                last_sent = time.monotonic()
            except Exception:
                return

    def _run(self) -> None:
        with self._ws_lock:
            ws = self._ws
        if ws is None:
            return
        done = threading.Event()
        sender = threading.Thread(target=self._sender, args=(ws, done),
                                  name="stt-deepgram-tx", daemon=True)
        sender.start()
        try:
            while not self._stop.is_set():
                try:
                    raw = ws.recv(timeout=0.2)
                except TimeoutError:
                    continue
                self._handle(raw)
        except (ConnectionClosed, OSError, WebSocketException):
            if not self._stop.is_set():
                self._on_event(TranscriptEvent("error", error=errors.offline(_LABEL)))
        finally:
            done.set()
            safe_close(ws)
            sender.join(timeout=1.5)

    def stop(self) -> None:
        self._stop.set()
        with self._ws_lock:
            ws, self._ws = self._ws, None
        if ws is not None:
            try:
                ws.send(json.dumps({"type": "CloseStream"}))
            except Exception:
                pass
        try:
            self._send_q.put_nowait(None)
        except queue.Full:
            pass
        safe_close(ws)
        thread, self._thread = self._thread, None
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)


def transcribe_batch(url: str, key: str, audio: np.ndarray, *, model: str = "nova-3",
                     language: str = "en", timeout: int = 25) -> str:
    """Transcribe one WAV clip over Deepgram's pre-recorded REST endpoint."""
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    clip = wav_bytes(audio)
    if not clip:
        return ""
    batch_model = "nova-3" if model.lower().startswith("flux") else (model or "nova-3")
    params = {"model": batch_model, "smart_format": "true"}
    if language and language.lower() != "auto":
        params["language"] = language
    else:
        params["detect_language"] = "true"
    endpoint = f"{url.rstrip('/')}/v1/listen?{urlencode(params)}"
    headers = {"Authorization": f"Token {key}", "Content-Type": "audio/wav"}
    try:
        with providers.http_session().post(
            endpoint, data=clip, headers=headers, auth=providers._as_it_is,
            timeout=(8, timeout), stream=True, proxies=providers._way(endpoint),
            allow_redirects=False,
        ) as reply:
            if reply.status_code != 200:
                providers._stay(reply)
                raise errors.from_status(_LABEL, reply.status_code, providers._detail(reply))
            raw = providers._body(reply)
    except requests.Timeout as error:
        raise errors.timeout(_LABEL) from error
    except requests.RequestException as error:
        raise errors.offline(_LABEL) from error
    try:
        payload = json.loads(raw)
        alts = payload["results"]["channels"][0]["alternatives"]
        text = str(alts[0].get("transcript", "")) if alts else ""
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        raise errors.wrong_address() from error
    return clean_transcript(text, language)


def test_key(url: str, key: str, timeout: int = 12) -> list[str]:
    """Verify a Deepgram API key via GET /v1/auth/token."""
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/v1/auth/token",
              {"Authorization": f"Token {key}"}, _LABEL, timeout=timeout)
    return ["flux-general-en", "flux-general-multi", "nova-3"]
