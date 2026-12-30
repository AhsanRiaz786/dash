"""ElevenLabs Scribe realtime WebSocket and batch speech-to-text."""

from __future__ import annotations

import base64
import json
import queue
import threading
import time
from typing import Dict, List, Optional
from urllib.parse import urlencode

import numpy as np
import requests
from websockets.exceptions import ConnectionClosed, WebSocketException

from dash_app.core.address import sound, to_ws
from dash_app.engine import errors, providers
from dash_app.engine.errors import AnswerError
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import (ChunkBuffer, LiveSTT, OnEvent, TranscriptEvent,
                                      cap_keyterms, check_key, clean_transcript, http_json,
                                      open_ws, pcm16, safe_close, wav_bytes)

_LABEL = "ElevenLabs"
_CHUNK_SAMPLES = RATE // 10  # 100 ms frames


class ElevenLabsSTT(LiveSTT):
    """Streams PCM16 to ElevenLabs Scribe with turn prediction and session resume."""

    streaming = True

    def __init__(self, url: str, model: str, key: str, *, language: str = "en",
                 eager: bool = True) -> None:
        self._url = url.rstrip("/")
        self._model = model or "scribe_v3_live"
        self._key = key
        self._language = language
        self._eager = eager
        self._on_event: OnEvent = lambda _event: None
        self._send_q: "queue.Queue[Optional[dict]]" = queue.Queue(maxsize=256)
        self._chunks = ChunkBuffer(_CHUNK_SAMPLES)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._ws = None
        self._ws_lock = threading.Lock()
        self._session_id = ""
        self._resume_token = ""
        self._last_segment: Optional[int] = None
        self._reconnects = 0

    def _ws_url(self) -> str:
        base = to_ws(self._url).rstrip("/")
        params: List[tuple[str, str]] = [
            ("model_id", self._model),
            ("audio_format", "pcm_16000"),
            ("no_verbatim", "true"),
            ("filter_background_audio", "true"),
            ("enable_session_resume", "true"),
            ("keepalive_interval_ms", "5000"),
        ]
        if "v3" in self._model:
            params.append(("commit_strategy", "turn_prediction"))
            params.append(("end_of_turn_threshold", "0.88"))
            params.append(("end_of_turn_silence_ms", "450"))
            if self._eager:
                params.append(("eager_end_of_turn_threshold", "0.5"))
        else:
            params.append(("commit_strategy", "vad"))
            params.append(("vad_silence_threshold_secs", "0.7"))
        if self._language and self._language.lower() != "auto":
            params.append(("language_code", self._language))
        else:
            params.append(("multilang_mode", "true"))
        for term in cap_keyterms(max_terms=100, max_chars=1000):
            params.append(("keyterms", term))
        return f"{base}/v1/speech-to-text/realtime?{urlencode(params)}"

    def _headers(self, resuming: bool) -> Dict[str, str]:
        headers = {"xi-api-key": self._key}
        if resuming and self._session_id and self._resume_token:
            headers["xi-session-id"] = self._session_id
            headers["xi-resume-token"] = self._resume_token
            if self._last_segment is not None:
                headers["xi-resume-last-segment-index"] = str(self._last_segment)
        return headers

    def start(self, on_event: OnEvent) -> None:
        check_key(self._key, _LABEL)
        if not to_ws(self._url):
            raise errors.wrong_address()
        self._on_event = on_event
        self._stop.clear()
        ws = open_ws(self._ws_url(), self._headers(resuming=False), _LABEL)
        with self._ws_lock:
            self._ws = ws
        self._thread = threading.Thread(target=self._run, name="stt-elevenlabs", daemon=True)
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

    def _send_audio(self, block: np.ndarray, commit: bool = False) -> None:
        data = base64.b64encode(pcm16(block)).decode("ascii") if len(block) else ""
        self._enqueue({
            "message_type": "input_audio_chunk",
            "audio_base_64": data,
            "commit": commit,
            "sample_rate": RATE,
        })

    def feed(self, block: np.ndarray) -> None:
        for chunk in self._chunks.push(block):
            self._send_audio(chunk, commit=False)

    def flush(self) -> None:
        tail = self._chunks.drain()
        if tail is not None:
            self._send_audio(tail, commit=True)
        else:
            self._enqueue({
                "message_type": "input_audio_chunk",
                "audio_base_64": "",
                "commit": True,
                "sample_rate": RATE,
            })

    def _handle(self, raw: object) -> None:
        if not isinstance(raw, str):
            return
        try:
            msg = json.loads(raw)
        except ValueError:
            return
        if not isinstance(msg, dict):
            return
        kind = str(msg.get("message_type") or msg.get("type") or "")
        if kind in ("session_started", "session_resumed"):
            self._session_id = str(msg.get("session_id") or self._session_id)
            self._resume_token = str(msg.get("resume_token") or self._resume_token)
            if "last_segment_index" in msg and isinstance(msg["last_segment_index"], int):
                self._last_segment = msg["last_segment_index"]
            return
        if kind == "partial_transcript":
            text = str(msg.get("text", "")).strip()
            if text:
                self._on_event(TranscriptEvent("interim", text))
            return
        if kind == "eager_end_of_turn":
            text = clean_transcript(str(msg.get("text", "")), self._language)
            if text:
                self._on_event(TranscriptEvent("eager", text))
            return
        if kind == "turn_resumed":
            self._on_event(TranscriptEvent("resumed"))
            return
        if kind in ("committed_transcript", "committed_transcript_with_timestamps"):
            idx = msg.get("segment_index")
            if isinstance(idx, int):
                self._last_segment = idx
            text = clean_transcript(str(msg.get("text", "")), self._language)
            if text:
                self._on_event(TranscriptEvent("final", text, turn_end=True))
            return
        if "error" in kind or kind in ("auth_error", "quota_exceeded", "rate_limited"):
            detail = str(msg.get("error") or msg.get("message") or "")
            status = 401 if "auth" in kind else 429 if "quota" in kind or "rate" in kind else 500
            self._on_event(TranscriptEvent("error", error=errors.from_status(_LABEL, status, detail)))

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
        while not self._stop.is_set():
            with self._ws_lock:
                ws = self._ws
            if ws is None:
                return
            done = threading.Event()
            sender = threading.Thread(target=self._sender, args=(ws, done),
                                      name="stt-elevenlabs-tx", daemon=True)
            sender.start()
            dropped = False
            try:
                while not self._stop.is_set():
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
            if not dropped or self._stop.is_set():
                return
            if self._session_id and self._resume_token and self._reconnects < 2:
                self._reconnects += 1
                time.sleep(0.15)
                try:
                    ws = open_ws(self._ws_url(), self._headers(resuming=True), _LABEL)
                    with self._ws_lock:
                        self._ws = ws
                    continue
                except AnswerError as error:
                    if not self._stop.is_set():
                        self._on_event(TranscriptEvent("error", error=error))
                    return
            self._on_event(TranscriptEvent("error", error=errors.offline(_LABEL)))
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


def transcribe_batch(url: str, key: str, audio: np.ndarray, *, model: str = "scribe_v3",
                     language: str = "en", timeout: int = 25) -> str:
    """Transcribe one clip via ElevenLabs' multipart REST endpoint."""
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    clip = wav_bytes(audio)
    if not clip:
        return ""
    endpoint = f"{url.rstrip('/')}/v1/speech-to-text"
    data = {"model_id": "scribe_v3" if "live" in model or "realtime" in model else model}
    if language and language.lower() != "auto":
        data["language_code"] = language
    files = {"file": ("speech.wav", clip, "audio/wav")}
    try:
        with providers.http_session().post(
            endpoint, data=data, files=files, headers={"xi-api-key": key},
            auth=providers._as_it_is, timeout=(8, timeout), stream=True,
            proxies=providers._way(endpoint), allow_redirects=False,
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
    return clean_transcript(str(payload.get("text", "")), language)


def test_key(url: str, key: str, timeout: int = 12) -> list[str]:
    """Verify an ElevenLabs API key via GET /v1/user."""
    check_key(key, _LABEL)
    if not sound(url):
        raise errors.wrong_address()
    http_json("GET", f"{url.rstrip('/')}/v1/user", {"xi-api-key": key}, _LABEL, timeout=timeout)
    return ["scribe_v3_live", "scribe_v2_realtime"]
