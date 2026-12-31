"""Fast REST speech-to-text for Groq and OpenAI-compatible servers."""

from __future__ import annotations

import itertools
import json
import threading
import time
from collections import deque
from typing import Deque, Optional, Sequence, Tuple

import numpy as np
import requests

from dash_app.core import log, reports
from dash_app.core.address import sound
from dash_app.engine import errors, providers, vocabulary
from dash_app.engine.errors import AnswerError
from dash_app.engine.sound import RATE
from dash_app.engine.stt.base import (LiveSTT, OnEvent, TranscriptEvent, cap_terms, check_key,
                                      clean_transcript, wav_bytes)
from dash_app.engine.stt.lasting import FINAL

_log = log.get("speech")


def _label(provider: str) -> str:
    return {"groq": "Groq", "other": "Your provider"}.get(provider, provider.title())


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
                    backup_key: str = "", language: str = "en", terms: Sequence[str] = (), strictness: int = 50,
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
    known = cap_terms(terms, most=60, room=600)  # the model reads no more than 224 tokens of it
    if known:
        fields["prompt"] = vocabulary.sentence(known)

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
        if reply.status_code == 400 and fmt == "verbose_json" and provider == "other":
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


class ClipSTT(LiveSTT):
    """Writes down one piece of speech after the other, off the listening thread. A failed piece is tried again."""

    streaming = False

    def __init__(self, provider: str, url: str, model: str, key: str, *, backup_key: str = "",
                 language: str = "en", terms: Sequence[str] = (), patience: float = 6.0) -> None:
        self._terms = list(terms)
        self._ask = lambda audio, strictness: transcribe_rest(
            provider, url, model, key, audio, backup_key=backup_key, language=language, terms=self._terms,
            strictness=strictness)
        self._label, self._patience = _label(provider), patience
        self._on_event: OnEvent = lambda _event: None
        self._jobs: Deque[Tuple[np.ndarray, int]] = deque(maxlen=16)  # far behind, the oldest goes
        self._more, self._stop = threading.Event(), threading.Event()
        self._worker: Optional[threading.Thread] = None

    @property
    def pending(self) -> int:  # type: ignore[override]
        return len(self._jobs)

    def start(self, on_event: OnEvent) -> None:
        self._on_event = on_event
        self._worker = threading.Thread(target=self._run, name="stt-clips", daemon=True)
        self._worker.start()

    def feed(self, block: np.ndarray) -> None:
        """It takes whole pieces only."""

    def submit(self, audio: np.ndarray, strictness: int = 50) -> None:
        if len(audio):
            self._jobs.append((audio, strictness))
            self._more.set()

    def expect(self, terms: Sequence[str]) -> None:
        self._terms = list(terms)

    def unwritten(self) -> np.ndarray:
        pause = np.zeros(RATE, np.float32)
        return np.concatenate([part for audio, _strictness in list(self._jobs) for part in (audio, pause)] or [pause[:0]])

    def _run(self) -> None:
        while not self._stop.is_set():
            if not self._jobs:
                self._more.wait(0.5)
                self._more.clear()
                continue
            job = self._jobs[0]
            text = self._write(*job)
            if text is None:
                return
            if self._stop.is_set():
                return
            if text:
                self._on_event(TranscriptEvent("final", text))
            if self._jobs and self._jobs[0] is job:  # only now, so that nobody takes it for finished before its text is out
                self._jobs.popleft()

    def _write(self, audio: np.ndarray, strictness: int) -> Optional[str]:
        """None when it is of no use to go on."""
        began, told = time.monotonic(), False
        for wait in itertools.chain((0.4, 1.0, 2.0, 4.0), itertools.repeat(8.0)):
            try:
                text = self._ask(audio, strictness)
                if told:
                    self._on_event(TranscriptEvent("back"))
                return text
            except AnswerError as error:
                problem = error
            except Exception as error:
                _log.warning("%s sent something odd: %s", self._label, type(error).__name__)
                reports.tell(error)
                problem = errors.offline(self._label)
            if problem.kind in FINAL or time.monotonic() - began > self._patience:
                self._on_event(TranscriptEvent("error", error=problem, gone=True))
                return None
            if not told:
                told = True
                self._on_event(TranscriptEvent("away"))
            if self._stop.wait(wait):
                return None
        return None

    def stop(self) -> None:
        self._stop.set()
        self._more.set()
        worker, self._worker = self._worker, None
        if worker is not None and worker is not threading.current_thread():
            worker.join(timeout=2)
