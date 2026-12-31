"""Keeps a live speech service going: one error is no reason to stop, and a dropped line is opened again.

What was said while the line was down is kept and sent as soon as it is back.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any, Callable, Deque, List, Optional, Sequence

import numpy as np

from dash_app.core import log
from dash_app.engine import errors
from dash_app.engine.errors import AnswerError
from dash_app.engine.sound import BLOCK, RATE
from dash_app.engine.stt.base import LiveSTT, OnEvent, TranscriptEvent

_log = log.get("speech")
_WAITS = (0.2, 0.8, 2.0, 4.0, 8.0)      # seconds before each new attempt, the last one again and again
_KEEP = 24 * RATE // BLOCK              # blocks of sound to send once more
_ODD, _WITHIN = 4, 20.0                 # so many errors in so many seconds mean that the line is no good
_DROPS, _MINUTE = 5, 60.0
FINAL = ("bad_key", "no_key", "address", "model_gone", "no_model", "rejected", "limit", "quota", "daily", "region")  # trying again changes nothing


class Lasting(LiveSTT):
    """Events of its own: "away" when the service can't be reached for a moment, and "back"."""

    def __init__(self, make: Callable[[Sequence[str]], LiveSTT], terms: Sequence[str], patience: float) -> None:
        self._terms = list(terms)
        self._make, self._patience = lambda: make(self._terms), patience
        self._inner: LiveSTT = self._make()
        self.streaming, self.turns = self._inner.streaming, self._inner.turns
        self._on_event: OnEvent = lambda _event: None
        self._since: Deque[Optional[np.ndarray]] = deque(maxlen=_KEEP)  # sound without a text yet. None: a pause
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._up = False
        self._fell: Optional[LiveSTT] = None   # went down before it was in use
        self._errors: Deque[float] = deque(maxlen=_ODD)
        self._drops: Deque[float] = deque(maxlen=_DROPS)

    def _hears(self, engine: LiveSTT) -> OnEvent:
        return lambda event: self._heard(engine, event)

    def start(self, on_event: OnEvent) -> None:
        self._on_event = on_event
        for wait in (*_WAITS[:2], None):
            try:
                self._inner.start(self._hears(self._inner))
                with self._lock:
                    self._up = self._fell is not self._inner
                if not self._up:
                    raise errors.offline("The speech service")
                return
            except AnswerError as problem:
                if problem.kind in FINAL or wait is None or self._stop.wait(wait):
                    raise
                self._inner = self._make()

    def feed(self, block: np.ndarray) -> None:
        with self._lock:
            self._since.append(block)
            if self._up:
                self._inner.feed(block)

    def flush(self) -> None:
        with self._lock:
            self._since.append(None)
            if self._up:
                self._inner.flush()

    def expect(self, terms: Sequence[str]) -> None:
        with self._lock:
            self._terms = list(terms)
            if self._up:
                self._inner.expect(terms)

    def unwritten(self) -> np.ndarray:
        with self._lock:
            blocks = [block for block in self._since if block is not None]
        return np.concatenate(blocks) if blocks else np.zeros(0, np.float32)

    def _heard(self, engine: LiveSTT, event: TranscriptEvent) -> None:
        if engine is not self._inner or self._stop.is_set():
            return  # a line that was given up
        if event.kind != "error":
            if event.kind == "final":
                self._errors.clear()
                with self._lock:  # what came after the last pause may still be on its way
                    kept: List[Any] = list(self._since)
                    last = max((n for n, block in enumerate(kept) if block is None), default=len(kept) - 1)
                    self._since.clear()
                    self._since.extend(kept[last + 1:])
            self._on_event(event)
            return
        problem, now = event.error, time.monotonic()
        assert problem is not None
        if problem.kind in FINAL:
            self._give_up(problem)
            return
        _log.info("The speech service had a problem: %s%s", problem.kind, ", the line is down" if event.gone else "")
        self._errors.append(now)
        if not event.gone and not (len(self._errors) == _ODD and now - self._errors[0] < _WITHIN):
            return
        with self._lock:
            if not self._up:
                self._fell = engine
                return
            self._up = False
        self._drops.append(now)
        if len(self._drops) == _DROPS and now - self._drops[0] < _MINUTE:
            self._give_up(problem)
            return
        threading.Thread(target=self._again, args=(engine, problem), name="stt-again", daemon=True).start()

    def _give_up(self, problem: AnswerError) -> None:
        with self._lock:
            self._up = False
        self._on_event(TranscriptEvent("error", error=problem, gone=True))

    def _again(self, old: LiveSTT, problem: AnswerError) -> None:
        old.stop()
        began, told, tries = time.monotonic(), False, 0
        while not self._stop.wait(_WAITS[min(tries, len(_WAITS) - 1)]):
            tries += 1
            fresh = self._make()
            self._inner = fresh
            try:
                fresh.start(self._hears(fresh))
            except AnswerError as error:
                problem = error
                if error.kind in FINAL or time.monotonic() - began > self._patience:
                    if not self._stop.is_set():
                        self._give_up(problem)
                    return
                if not told:
                    told = True
                    self._on_event(TranscriptEvent("away"))
                continue
            with self._lock:
                if self._stop.is_set():
                    fresh.stop()
                    return
                if self._fell is fresh:
                    continue
                self._errors.clear()
                for block in self._since:
                    fresh.flush() if block is None else fresh.feed(block)
                self._up = True
            if told:
                self._on_event(TranscriptEvent("back"))
            return

    def stop(self) -> None:
        self._stop.set()
        with self._lock:
            self._up = False
        self._inner.stop()
