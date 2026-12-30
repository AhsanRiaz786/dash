"""OpenAI GA Realtime transcription WebSocket (24 kHz) and batch REST STT."""

from __future__ import annotations

import base64
import json
import queue
import threading
from typing import Dict, Optional

import numpy as np
from websockets.exceptions import ConnectionClosed, WebSocketException

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import (CS_KEYTERMS, PROMPT_HINT, ChunkBuffer, LiveSTT, OnEvent,
                                      TranscriptEvent, check_key, clean_transcript, http_json,
                                      open_ws, pcm16, resample_16k_to_24k, safe_close, strip_v1)
from dash_app.engine.stt.groq_stt import transcribe_rest

_LABEL = "OpenAI"
_CHUNK_SAMPLES = RATE // 10  # 100 ms input at 16 kHz -> 2400 samples at 24 kHz


class OpenAISTT(LiveSTT):
    """Streams 24 kHz PCM16 to OpenAI's GA realtime transcription socket."""

    streaming = True

    def __init__(self, url: str, model: str, key: str, *, language: str = "en") -> None:
        self._url = url.rstrip("/")
        self._model = model or "gpt-live-transcribe"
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
        return f"{base}/v1/realtime?intent=transcription"

    def _headers(self) -> Dict[str, str]:
        # GA realtime transcription uses Bearer auth without OpenAI-Beta.
        return {"Authorization": f"Bearer {self._key}"}

    def _session_update(self) -> dict:
        transcription: dict = {
            "model": self._model,
            "prompt": PROMPT_HINT,
            "keywords": list(CS_KEYTERMS[:25]),
            "delay": "minimal",
        }
        if self._language and self._language.lower() != "auto":
            transcription["languages"] = [self._language]
        return {
            "type": "session.update",
            "session": {
                "type": "transcription",
                "audio": {
                    "input": {
                        "format": {"type": "audio/pcm", "rate": 24000},
                        "transcription": transcription,
                        "turn_detection": None,
                    }
                },
            },
        }

    def start(self, on_event: OnEvent) -> None:
        check_key(self._key, _LABEL)
        if not to_ws(self._url):
            raise errors.wrong_address()
        self._on_event = on_event
        self._stop.clear()
        ws = open_ws(self._ws_url(), self._headers(), _LABEL)
        try:
            ws.send(json.dumps(self._session_update()))
        except Exception as error:
            safe_close(ws)
            raise errors.offline(_LABEL) from error
        with self._ws_lock:
            self._ws = ws
        self._thread = threading.Thread(target=self._run, name="stt-openai", daemon=True)
        self._thread.start()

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
        up = resample_16k_to_24k(block)
        encoded = base64.b64encode(pcm16(up)).decode("ascii")
        self._enqueue({"type": "input_audio_buffer.append", "audio": encoded})

    def feed(self, block: np.ndarray) -> None:
        for chunk in self._chunks.push(block):
            self._send_audio(chunk)

    def flush(self) -> None:
        tail = self._chunks.drain()
        if tail is not None:
            self._send_audio(tail)
        self._enqueue({"type": "input_audio_buffer.commit"})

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
        if kind == "conversation.item.input_audio_transcription.delta":
            delta = str(msg.get("delta", ""))
            if delta:
                self._partial += delta
                shown = self._partial.strip()
                if shown:
                    self._on_event(TranscriptEvent("interim", shown))
            return
        if kind == "conversation.item.input_audio_transcription.completed":
            text = str(msg.get("transcript", "")).strip() or self._partial.strip()
            self._partial = ""
            cleaned = clean_transcript(text, self._language)
            if cleaned:
                self._on_event(TranscriptEvent("final", cleaned, turn_end=True))
            return
        if kind in ("conversation.item.input_audio_transcription.failed", "error"):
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
                                  name="stt-openai-tx", daemon=True)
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
        try:
            self._send_q.put_nowait(None)
        except queue.Full:
            pass
        with self._ws_lock:
            ws, self._ws = self._ws, None
        safe_close(ws)
        thread, self._thread = self._thread, None
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)


def transcribe_batch(url: str, key: str, audio: np.ndarray, *,
                     model: str = "gpt-transcribe", language: str = "en",
                     strictness: int = 50, timeout: int = 25) -> str:
    batch_model = "gpt-transcribe" if model == "gpt-live-transcribe" else (model or "gpt-transcribe")
    return transcribe_rest(
        "openai", url, batch_model, key, audio,
        language=language, strictness=strictness, timeout=timeout,
        response_format="json",
    )


def test_key(url: str, key: str, timeout: int = 12) -> list[str]:
    """Verify an OpenAI API key via GET /models."""
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/models",
              {"Authorization": f"Bearer {key}"}, _LABEL, timeout=timeout)
    return ["gpt-live-transcribe", "gpt-transcribe", "gpt-realtime-whisper"]
