"""Gemini Live transcription over BidiGenerateContent and batch Interactions API."""

from __future__ import annotations

import base64
import json
import queue
import threading
import time
from typing import Dict, Optional

import numpy as np
import requests
from websockets.exceptions import ConnectionClosed, WebSocketException

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors, providers
from dash_app.engine.errors import AnswerError
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import (CS_KEYTERMS, ChunkBuffer, LiveSTT, OnEvent, TranscriptEvent,
                                      check_key, clean_transcript, open_ws, origin_of, pcm16,
                                      safe_close, wav_bytes)

_LABEL = "Gemini"
_CHUNK_SAMPLES = RATE // 10      # 100 ms frames
_MAX_SESSION_SECONDS = 570.0     # reconnect before Google's 10-minute cap
_MAX_IDLE_SECONDS = 90.0         # reconnect before Google's 120-second idle close


class GeminiSTT(LiveSTT):
    """Streams PCM16 to Gemini Live using header auth and Hybrid VAD flushes."""

    streaming = True

    def __init__(self, url: str, model: str, key: str, *, language: str = "en",
                 smart: bool = True) -> None:
        self._url = url.rstrip("/")
        self._model = model or "gemini-transcribe-live-1"
        self._key = key
        self._language = language
        self._smart = smart
        self._on_event: OnEvent = lambda _event: None
        self._send_q: "queue.Queue[Optional[dict]]" = queue.Queue(maxsize=256)
        self._chunks = ChunkBuffer(_CHUNK_SAMPLES)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._ws = None
        self._ws_lock = threading.Lock()
        self._connected_at = 0.0
        self._last_audio_at = 0.0
        self._partial = ""

    def _ws_url(self) -> str:
        origin = origin_of(to_ws(self._url))
        return f"{origin}/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"

    def _headers(self) -> Dict[str, str]:
        return {"x-goog-api-key": self._key}

    def _setup_message(self) -> dict:
        model_name = self._model if self._model.startswith("models/") else f"models/{self._model}"
        transcription: dict = {
            "mode": "SMART" if self._smart else "VERBATIM",
            "customVocabulary": list(CS_KEYTERMS),
        }
        if self._language and self._language.lower() != "auto":
            transcription["languageCodes"] = [self._language]
        return {
            "setup": {
                "model": model_name,
                "generationConfig": {"responseModalities": ["TEXT"]},
                "inputAudioTranscription": transcription,
            }
        }

    def _connect(self):
        ws = open_ws(self._ws_url(), self._headers(), _LABEL)
        try:
            ws.send(json.dumps(self._setup_message()))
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
                if isinstance(msg, dict) and "setupComplete" in msg:
                    now = time.monotonic()
                    self._connected_at = now
                    self._last_audio_at = now
                    return ws
                if isinstance(msg, dict) and msg.get("error"):
                    err = msg["error"]
                    detail = str(err.get("message", "")) if isinstance(err, dict) else str(err)
                    code = int(err.get("code", 500)) if isinstance(err, dict) else 500
                    raise errors.from_status(_LABEL, code, detail)
            raise errors.timeout(_LABEL)
        except Exception:
            safe_close(ws)
            raise

    def start(self, on_event: OnEvent) -> None:
        check_key(self._key, _LABEL, where="Settings, AI account.")
        if not to_ws(self._url):
            raise errors.wrong_address()
        self._on_event = on_event
        self._stop.clear()
        ws = self._connect()
        with self._ws_lock:
            self._ws = ws
        self._thread = threading.Thread(target=self._run, name="stt-gemini", daemon=True)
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
        self._last_audio_at = time.monotonic()
        encoded = base64.b64encode(pcm16(block)).decode("ascii")
        self._enqueue({
            "realtimeInput": {
                "audio": {"data": encoded, "mimeType": f"audio/pcm;rate={RATE}"},
            }
        })

    def feed(self, block: np.ndarray) -> None:
        for chunk in self._chunks.push(block):
            self._send_audio(chunk)

    def flush(self) -> None:
        tail = self._chunks.drain()
        if tail is not None:
            self._send_audio(tail)
        # Hybrid VAD: signal end of the speaker's turn so Gemini emits final text immediately.
        self._enqueue({"realtimeInput": {"audioStreamEnd": True}})

    def _handle(self, raw: object) -> None:
        if not isinstance(raw, str):
            return
        try:
            msg = json.loads(raw)
        except ValueError:
            return
        if not isinstance(msg, dict):
            return
        if msg.get("error"):
            err = msg["error"]
            detail = str(err.get("message", "")) if isinstance(err, dict) else str(err)
            code = int(err.get("code", 500)) if isinstance(err, dict) else 500
            self._on_event(TranscriptEvent("error", error=errors.from_status(_LABEL, code, detail)))
            return
        content = msg.get("serverContent")
        if not isinstance(content, dict):
            return
        tx = content.get("inputTranscription")
        if isinstance(tx, dict):
            piece = str(tx.get("text", "")).strip()
            finished = bool(tx.get("finished"))
            if piece:
                self._partial = piece if len(piece) >= len(self._partial) else f"{self._partial} {piece}".strip()
                if finished:
                    cleaned = clean_transcript(self._partial, self._language)
                    self._partial = ""
                    if cleaned:
                        self._on_event(TranscriptEvent("final", cleaned, turn_end=True))
                else:
                    self._on_event(TranscriptEvent("interim", self._partial))
            elif finished and self._partial:
                cleaned = clean_transcript(self._partial, self._language)
                self._partial = ""
                if cleaned:
                    self._on_event(TranscriptEvent("final", cleaned, turn_end=True))
        if content.get("turnComplete") or content.get("generationComplete"):
            if self._partial:
                cleaned = clean_transcript(self._partial, self._language)
                self._partial = ""
                if cleaned:
                    self._on_event(TranscriptEvent("final", cleaned, turn_end=True))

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

    def _needs_rotate(self) -> bool:
        now = time.monotonic()
        return (now - self._connected_at >= _MAX_SESSION_SECONDS
                or now - self._last_audio_at >= _MAX_IDLE_SECONDS)

    def _run(self) -> None:
        while not self._stop.is_set():
            with self._ws_lock:
                ws = self._ws
            if ws is None:
                return
            done = threading.Event()
            sender = threading.Thread(target=self._sender, args=(ws, done),
                                      name="stt-gemini-tx", daemon=True)
            sender.start()
            rotate = False
            dropped = False
            try:
                while not self._stop.is_set():
                    if self._needs_rotate():
                        rotate = True
                        break
                    try:
                        raw = ws.recv(timeout=0.2)
                    except TimeoutError:
                        continue
                    self._handle(raw)
            except (ConnectionClosed, OSError, WebSocketException):
                dropped = not self._stop.is_set()
            finally:
                done.set()
                safe_close(ws)
                sender.join(timeout=1.5)
            if self._stop.is_set():
                return
            if rotate or dropped:
                try:
                    ws = self._connect()
                    with self._ws_lock:
                        self._ws = ws
                    continue
                except AnswerError as error:
                    if not self._stop.is_set():
                        self._on_event(TranscriptEvent("error", error=error))
                    return
            return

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
                     model: str = "gemini-transcribe-1", language: str = "en",
                     smart: bool = True, timeout: int = 25) -> str:
    """Transcribe one clip via Gemini's Interactions API."""
    check_key(key, _LABEL, where="Settings, AI account.")
    if not sound(url):
        raise errors.wrong_address()
    clip = wav_bytes(audio)
    if not clip:
        return ""
    batch_model = "gemini-transcribe-1" if "live" in model else (model or "gemini-transcribe-1")
    endpoint = f"{url.rstrip('/')}/interactions"
    body = {
        "model": batch_model,
        "input": [
            {
                "type": "audio",
                "data": base64.b64encode(clip).decode("ascii"),
                "mime_type": "audio/wav",
            }
        ],
        "config": {
            "mode": "SMART" if smart else "VERBATIM",
            **({"language_codes": [language]} if language and language.lower() != "auto" else {}),
        },
    }
    try:
        with providers.http_session().post(
            endpoint, json=body, headers={"x-goog-api-key": key}, auth=providers._as_it_is,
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
    except ValueError as error:
        raise errors.wrong_address() from error
    if not isinstance(payload, dict):
        raise errors.wrong_address()
    text = str(payload.get("text") or "")
    if not text:
        outputs = payload.get("outputs")
        if isinstance(outputs, list):
            text = " ".join(str(item.get("text", "")).strip() for item in outputs if isinstance(item, dict))
    return clean_transcript(text, language)


def test_key(url: str, key: str, timeout: int = 12) -> list[str]:
    """Reuse Gemini's model listing check for key validation."""
    return providers.models("gemini", url, key, timeout=timeout)
