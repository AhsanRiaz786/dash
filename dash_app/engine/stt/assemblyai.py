"""AssemblyAI v3 streaming binary WebSocket STT and key validation."""

from __future__ import annotations

import json
import queue
import threading
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlencode

import numpy as np
from websockets.exceptions import ConnectionClosed, WebSocketException

from dash_app.core.address import host, sound, to_ws
from dash_app.engine import errors
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import (ChunkBuffer, LiveSTT, OnEvent, TranscriptEvent,
                                      cap_keyterms, check_key, clean_transcript, http_json,
                                      open_ws, pcm16, safe_close)

_LABEL = "AssemblyAI"
_CHUNK_SAMPLES = int(RATE * 0.064)  # 64 ms binary frames


class AssemblyAISTT(LiveSTT):
    """Streams raw binary PCM16 to AssemblyAI v3 with raw Authorization header."""

    streaming = True

    def __init__(self, url: str, model: str, key: str, *, language: str = "en") -> None:
        self._url = url.rstrip("/")
        self._model = model or "assemblyai-stt-3-7-realtime-agent"
        self._key = key
        self._language = language
        self._on_event: OnEvent = lambda _event: None
        self._send_q: "queue.Queue[object]" = queue.Queue(maxsize=256)
        self._chunks = ChunkBuffer(_CHUNK_SAMPLES)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._ws = None
        self._ws_lock = threading.Lock()
        self._last_partial = ""

    def _ws_url(self) -> str:
        base = to_ws(self._url).rstrip("/")
        params: List[Tuple[str, str]] = [
            ("sample_rate", str(RATE)),
            ("encoding", "pcm_s16le"),
            ("speech_model", self._model),
            ("mode", "min_latency"),
            ("include_partial_turns", "true"),
            ("session_heartbeat", "true"),
        ]
        if self._language and self._language.lower() != "auto":
            params.append(("language_codes", json.dumps([self._language])))
        params.append(("keyterms_prompt", json.dumps(list(cap_keyterms(max_terms=100, max_chars=1000)))))
        return f"{base}/v3/ws?{urlencode(params)}"

    def _headers(self) -> Dict[str, str]:
        # AssemblyAI expects the raw API key with no Bearer prefix.
        return {"Authorization": self._key}

    def start(self, on_event: OnEvent) -> None:
        check_key(self._key, _LABEL)
        if not to_ws(self._url):
            raise errors.wrong_address()
        self._on_event = on_event
        self._stop.clear()
        ws = open_ws(self._ws_url(), self._headers(), _LABEL)
        with self._ws_lock:
            self._ws = ws
        self._thread = threading.Thread(target=self._run, name="stt-assemblyai", daemon=True)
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
        self._enqueue(json.dumps({"type": "ForceEndpoint"}))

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
        if kind in ("Begin", "Termination"):
            return
        if kind == "SpeechStarted":
            self._on_event(TranscriptEvent("speech_start"))
            return
        if kind == "Turn":
            transcript = str(msg.get("transcript", "")).strip()
            end_of_turn = bool(msg.get("end_of_turn"))
            if end_of_turn:
                cleaned = clean_transcript(transcript or self._last_partial, self._language)
                self._last_partial = ""
                if cleaned:
                    self._on_event(TranscriptEvent("final", cleaned, turn_end=True))
            elif transcript:
                self._last_partial = transcript
                self._on_event(TranscriptEvent("interim", transcript))
            return
        if kind == "Error" or msg.get("error"):
            detail = str(msg.get("error") or msg.get("message") or "")
            self._on_event(TranscriptEvent("error", error=errors.from_status(_LABEL, 500, detail)))

    def _sender(self, ws, done: threading.Event) -> None:
        last_sent = time.monotonic()
        while not self._stop.is_set() and not done.is_set():
            try:
                msg = self._send_q.get(timeout=0.2)
            except queue.Empty:
                if time.monotonic() - last_sent >= 10.0:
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
                                  name="stt-assemblyai-tx", daemon=True)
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
                ws.send(json.dumps({"type": "Terminate"}))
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
                     model: str = "assemblyai-stt-3-7-realtime-agent",
                     language: str = "en", timeout: float = 20.0) -> str:
    """Stream a short clip rapidly over AssemblyAI v3 and wait for the final turn."""
    check_key(key, _LABEL)
    if not to_ws(url):
        raise errors.wrong_address()
    if not len(audio):
        return ""
    done = threading.Event()
    parts: List[str] = []
    partial = [""]
    caught: List[Exception] = []

    def on_event(event: TranscriptEvent) -> None:
        if event.kind == "final" and event.text:
            parts.append(event.text)
            done.set()
        elif event.kind == "interim" and event.text:
            partial[0] = event.text
        elif event.kind == "error" and event.error:
            caught.append(event.error)
            done.set()

    stream = AssemblyAISTT(url, model, key, language=language)
    stream.start(on_event)
    try:
        step = RATE // 10  # 100 ms chunks streamed immediately
        for pos in range(0, len(audio), step):
            stream.feed(audio[pos:pos + step])
        stream.flush()
        done.wait(timeout=timeout)
    finally:
        stream.stop()
    if caught and not parts:
        raise caught[0]
    text = " ".join(parts) if parts else partial[0]
    return clean_transcript(text, language)


def _check_url(url: str) -> str:
    hostname = host(url)
    if hostname == "streaming.assemblyai.com":
        return "https://api.assemblyai.com/v2/transcript?limit=1"
    if hostname == "streaming.eu.assemblyai.com":
        return "https://api.eu.assemblyai.com/v2/transcript?limit=1"
    return f"{url.rstrip('/')}/v2/transcript?limit=1"


def test_key(url: str, key: str, timeout: int = 12) -> list[str]:
    """Verify an AssemblyAI API key against /v2/transcript?limit=1."""
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", _check_url(url), {"Authorization": key}, _LABEL, timeout=timeout)
    return ["assemblyai-stt-3-7-realtime-agent", "assemblyai-stt-3-7-realtime", "universal-3-6-pro"]
