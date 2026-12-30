"""Fast REST speech-to-text for Groq and OpenAI-compatible servers."""

from __future__ import annotations

import json
import queue
import threading
from typing import Optional

import numpy as np
import requests

from dash_app.core.address import sound
from dash_app.engine import errors, providers
from dash_app.engine.errors import AnswerError
from dash_app.engine.stt.base import (PROMPT_HINT, LiveSTT, OnEvent, TranscriptEvent, check_key,
                                      clean_transcript, wav_bytes)

_STOP = object()


def _label(provider: str) -> str:
    return {"groq": "Groq", "openai": "OpenAI", "mistral": "Mistral",
            "other": "Your provider"}.get(provider, provider.title())


def _parse_transcript(data: dict, strictness: int, language: str) -> str:
    segments = data.get("segments")
    if isinstance(segments, list) and segments:
        most_silence = 0.9 - 0.6 * strictness / 100
        least_sure = -1.5 + strictness / 100
        kept = []
        for seg in segments:
            if not isinstance(seg, dict):
                continue
            no_speech = seg.get("no_speech_prob", 0.0)
            avg_log = seg.get("avg_logprob", 0.0)
            if no_speech <= most_silence and avg_log >= least_sure:
                piece = str(seg.get("text", "")).strip()
                if piece:
                    kept.append(piece)
        if kept:
            return clean_transcript(" ".join(kept), language)
        # If every segment was filtered out, treat the utterance as noise.
        return ""
    return clean_transcript(str(data.get("text", "")), language)


def transcribe_rest(provider: str, url: str, model: str, key: str, audio: np.ndarray, *,
                    backup_key: str = "", language: str = "en", strictness: int = 50,
                    timeout: int = 20, response_format: str = "verbose_json") -> str:
    """Send one short WAV clip over the pooled session and clean the transcript."""
    label = _label(provider)
    required = provider != "other"
    check_key(key, label, required=required,
              where="Settings, AI account." if provider == "groq" else "Settings, Listening.")
    if backup_key:
        check_key(backup_key, label, required=False, where="Settings, AI account.")
    if not sound(url):
        raise errors.wrong_address()
    if not model:
        raise errors.no_model(label)
    clip = wav_bytes(audio)
    if not clip:
        return ""
    endpoint = f"{url.rstrip('/')}/audio/transcriptions"
    fields = {"model": model, "response_format": response_format, "temperature": "0"}
    if language and language.lower() != "auto":
        fields["language"] = language
    if provider in ("groq", "openai", "other"):
        fields["prompt"] = PROMPT_HINT

    def send(active_key: str, fmt: str) -> requests.Response:
        headers = {"Authorization": f"Bearer {active_key}"} if active_key else {}
        data = {**fields, "response_format": fmt}
        files = {"file": ("speech.wav", clip, "audio/wav")}
        return providers.http_session().post(
            endpoint, data=data, files=files, headers=headers, auth=providers._as_it_is,
            timeout=(8, timeout), stream=True, proxies=providers._way(endpoint),
            allow_redirects=False,
        )

    active_key = key
    fmt = response_format
    try:
        reply = send(active_key, fmt)
        if reply.status_code == 429 and backup_key and provider == "groq":
            reply.close()
            active_key = backup_key
            reply = send(active_key, fmt)
        if reply.status_code == 400 and fmt == "verbose_json" and provider in ("other", "openai", "mistral"):
            reply.close()
            fmt = "json"
            reply = send(active_key, fmt)
        with reply:
            if reply.status_code != 200:
                providers._stay(reply)
                raise errors.from_status(label, reply.status_code, providers._detail(reply))
            raw = providers._body(reply)
    except requests.Timeout as error:
        raise errors.timeout(label) from error
    except requests.RequestException as error:
        raise errors.offline(label) from error
    try:
        payload = json.loads(raw)
    except ValueError as error:
        raise errors.wrong_address() from error
    if not isinstance(payload, dict):
        raise errors.wrong_address()
    return _parse_transcript(payload, strictness, language)


class GroqLiveSTT(LiveSTT):
    """Runs REST transcription off the audio loop so listening never blocks on HTTP."""

    streaming = False

    def __init__(self, provider: str, url: str, model: str, key: str, *,
                 backup_key: str = "", language: str = "en", timeout: int = 20) -> None:
        self._provider = provider
        self._url = url
        self._model = model
        self._key = key
        self._backup_key = backup_key
        self._language = language
        self._timeout = timeout
        self._on_event: OnEvent = lambda _event: None
        self._jobs: "queue.Queue[object]" = queue.Queue(maxsize=16)
        self._in_flight = 0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._worker: Optional[threading.Thread] = None

    @property
    def pending(self) -> int:
        with self._lock:
            return self._in_flight + self._jobs.qsize()

    def start(self, on_event: OnEvent) -> None:
        self._on_event = on_event
        self._stop.clear()
        self._worker = threading.Thread(target=self._run, name=f"stt-{self._provider}", daemon=True)
        self._worker.start()

    def feed(self, block: np.ndarray) -> None:
        _ = block

    def submit(self, audio: np.ndarray, strictness: int = 50) -> None:
        """Queue one detected utterance for background transcription."""
        if self._stop.is_set() or not len(audio):
            return
        try:
            self._jobs.put_nowait((audio, strictness))
        except queue.Full:
            # Drop the oldest queued utterance rather than falling minutes behind.
            try:
                self._jobs.get_nowait()
            except queue.Empty:
                pass
            try:
                self._jobs.put_nowait((audio, strictness))
            except queue.Full:
                pass

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                item = self._jobs.get(timeout=0.1)
            except queue.Empty:
                continue
            if item is _STOP:
                return
            audio, strictness = item  # type: ignore[misc]
            with self._lock:
                self._in_flight += 1
            try:
                text = transcribe_rest(
                    self._provider, self._url, self._model, self._key, audio,
                    backup_key=self._backup_key, language=self._language,
                    strictness=strictness, timeout=self._timeout,
                )
                if text and not self._stop.is_set():
                    self._on_event(TranscriptEvent("final", text, turn_end=False))
            except AnswerError as error:
                if not self._stop.is_set():
                    self._on_event(TranscriptEvent("error", error=error))
            except Exception as error:
                if not self._stop.is_set():
                    self._on_event(TranscriptEvent(
                        "error", error=errors.offline(_label(self._provider))))
                _ = error
            finally:
                with self._lock:
                    self._in_flight = max(0, self._in_flight - 1)

    def stop(self) -> None:
        self._stop.set()
        try:
            self._jobs.put_nowait(_STOP)
        except queue.Full:
            pass
        worker, self._worker = self._worker, None
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=2)
