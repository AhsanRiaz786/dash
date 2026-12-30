"""Mistral Voxtral realtime WebSocket and batch REST speech-to-text."""

from __future__ import annotations

import base64
import json
import queue
import threading
import time
from typing import Dict, Optional
from urllib.parse import urlencode

import numpy as np
from websockets.exceptions import ConnectionClosed, WebSocketException

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import (CS_KEYTERMS, ChunkBuffer, LiveSTT, OnEvent, TranscriptEvent,
                                      check_key, clean_transcript, http_json, open_ws, pcm16,
                                      safe_close, strip_v1)
from dash_app.engine.stt.groq_stt import transcribe_rest

_LABEL = "Mistral"
_CHUNK_SAMPLES = RATE // 10  # 100 ms PCM16 frames


class MistralSTT(LiveSTT):
    """Streams PCM16 to Mistral Voxtral realtime with instant flush support."""

    streaming = True

    def __init__(self, url: str, model: str, key: str, *, language: str = "en") -> None:
        self._url = url.rstrip("/")
        self._model = model or "voxtral-mini-transcribe-realtime-3"
        self._key = key
        self._language = language
        self._on_event: OnEvent = lambda _event: None
        self._send_q: "queue.Queue[Optional[dict]]" = queue.Queue(maxsize=256)
        self._chunks = ChunkBuffer(_CHUNK_SAMPLES)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._ws = None
        self._ws_lock = threading.Lock()
        self._partial = ""

    def _ws_url(self) -> str:
        base = strip_v1(to_ws(self._url))
        return f"{base}/v1/audio/transcriptions/realtime?{urlencode({'model': self._model})}"

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._key}"}

    def _session_update(self) -> dict:
        session: dict = {
            "audio_format": {"encoding": "pcm_s16le", "sample_rate": RATE},
            "target_streaming_delay_ms": 240,
            "context_bias": list(CS_KEYTERMS[:30]),
            "turn_detection": {},
        }
        if self._language and self._language.lower() != "auto":
            session["language"] = self._language
        return {"type": "session.update", "session": session}

    def start(self, on_event: OnEvent) -> None:
        check_key(self._key, _LABEL)
        if not to_ws(self._url):
            raise errors.wrong_address()
        self._on_event = on_event
        self._stop.clear()
        ws = open_ws(self._ws_url(), self._headers(), _LABEL)
        try:
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline and not self._stop.is_set():
                try:
                    raw = ws.recv(timeout=0.25)
                except TimeoutError:
                    continue
                if not isinstance(raw, str):
                    continue
                try:
                    msg = json.loads(raw)
                except ValueError:
                    continue
                if isinstance(msg, dict) and msg.get("type") == "session.created":
                    ws.send(json.dumps(self._session_update()))
                    with self._ws_lock:
                        self._ws = ws
                    self._thread = threading.Thread(target=self._run, name="stt-mistral", daemon=True)
                    self._thread.start()
                    return
                if isinstance(msg, dict) and msg.get("type") == "error":
                    detail = str((msg.get("error") or {}).get("message", ""))
                    raise errors.from_status(_LABEL, 500, detail)
            raise errors.timeout(_LABEL)
        except Exception:
            safe_close(ws)
            raise

    def _enqueue(self, payload: dict) -> None:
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

    def _send_audio(self, block: np.ndarray) -> None:
        if not len(block):
            return
        encoded = base64.b64encode(pcm16(block)).decode("ascii")
        self._enqueue({"type": "input_audio.append", "audio": encoded})

    def feed(self, block: np.ndarray) -> None:
        for chunk in self._chunks.push(block):
            self._send_audio(chunk)

    def flush(self) -> None:
        tail = self._chunks.drain()
        if tail is not None:
            self._send_audio(tail)
        self._enqueue({"type": "input_audio.flush_now"})

    def _emit_final(self, fallback_text: str = "") -> None:
        text = fallback_text.strip() or self._partial.strip()
        self._partial = ""
        cleaned = clean_transcript(text, self._language)
        if cleaned:
            self._on_event(TranscriptEvent("final", cleaned, turn_end=True))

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
        if kind == "transcription.text.delta":
            delta = str(msg.get("text") or msg.get("delta") or "")
            if delta:
                self._partial += delta
                shown = self._partial.strip()
                if shown:
                    self._on_event(TranscriptEvent("interim", shown))
            return
        if kind == "turn.eager_end":
            text = str(msg.get("text") or self._partial).strip()
            cleaned = clean_transcript(text, self._language)
            if cleaned:
                self._on_event(TranscriptEvent("eager", cleaned))
            return
        if kind == "turn.resume":
            self._on_event(TranscriptEvent("resumed"))
            return
        if kind in ("turn.end", "transcription.flush_done", "transcription.done"):
            self._emit_final(str(msg.get("text", "")))
            return
        if kind == "error":
            err = msg.get("error") or {}
            detail = str(err.get("message", "")) if isinstance(err, dict) else str(err)
            self._on_event(TranscriptEvent("error", error=errors.from_status(_LABEL, 500, detail)))

    def _sender(self, ws, done: threading.Event) -> None:
        while not self._stop.is_set() and not done.is_set():
            try:
                msg = self._send_q.get(timeout=0.1)
            except queue.Empty:
                continue
            if msg is None:
                return
            try:
                ws.send(json.dumps(msg))
            except Exception:
                return

    def _run(self) -> None:
        with self._ws_lock:
            ws = self._ws
        if ws is None:
            return
        done = threading.Event()
        sender = threading.Thread(target=self._sender, args=(ws, done),
                                  name="stt-mistral-tx", daemon=True)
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
                ws.send(json.dumps({"type": "input_audio.end"}))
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


def transcribe_batch(url: str, key: str, audio: np.ndarray, *,
                     model: str = "voxtral-mini-transcribe-realtime-3",
                     language: str = "en", strictness: int = 50,
                     timeout: int = 25) -> str:
    return transcribe_rest(
        "mistral", url, model or "voxtral-mini-transcribe-realtime-3", key, audio,
        language=language, strictness=strictness, timeout=timeout,
        response_format="json",
    )


def test_key(url: str, key: str, timeout: int = 12) -> list[str]:
    """Verify a Mistral API key via GET /models."""
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/models",
              {"Authorization": f"Bearer {key}"}, _LABEL, timeout=timeout)
    return ["voxtral-mini-transcribe-realtime-3"]
