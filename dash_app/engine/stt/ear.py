"""One live service while Dash listens: what goes in, what comes back, and when a question is over."""

from __future__ import annotations

import queue
from typing import Callable, List, Optional, Sequence, Tuple

import numpy as np

from dash_app.engine.errors import AnswerError
from dash_app.engine.stt.base import LiveSTT, TranscriptEvent

_LET_IT = 0.5     # seconds a service gets to notice the end by itself before it is told
_NEVER = 3.0      # so long after the last word its final text is no longer waited for


class Lost(Exception):
    """The service is of no use any more. What it never wrote down comes along."""

    def __init__(self, problem: AnswerError, sound: np.ndarray) -> None:
        super().__init__(problem.message)
        self.problem, self.sound = problem, sound


class Ear:
    def __init__(self, live: LiveSTT, on_away: Callable[[bool], None]) -> None:
        self.live, self._on_away = live, on_away
        self.interim, self.over = "", False       # words that may still change, and whether the speaker is done
        self._events: "queue.Queue[TranscriptEvent]" = queue.Queue()
        self._began: Optional[float] = None       # since when somebody speaks without a text for it
        self._spoke = False
        self._flush_at: Optional[float] = None
        self._pushed, self._word_at, self._guessed = False, 0.0, 0.0
        live.start(self._events.put)

    @property
    def waiting(self) -> bool:
        """More words are on their way."""
        return bool(self.interim) or self.live.pending > 0

    def step(self, blocks: Sequence[np.ndarray], finished: Optional[np.ndarray], speaking: bool, ended: bool,
             now: float, strictness: int) -> List[Tuple[str, float]]:
        """The new texts, each with how many seconds it took to say."""
        if speaking and not self._spoke:
            self._began = now
        self._spoke, self.over = speaking, False
        for block in blocks:
            self.live.feed(block)
        if finished is not None:
            self.live.submit(finished, strictness)
        if ended:
            self._flush_at = now + (_LET_IT if self.live.turns else 0)
        elif speaking:
            self._flush_at = None
        if self._flush_at is not None and now >= self._flush_at:
            self._flush_at = None
            if self._began is not None:
                self._pushed = True
                self.live.flush()
        heard: List[Tuple[str, float]] = []
        while True:
            try:
                event = self._events.get_nowait()
            except queue.Empty:
                break
            if event.kind == "interim":
                self.interim, self._word_at = event.text, now
            elif event.kind == "final":
                if now - self._guessed > _NEVER:   # otherwise its words were taken already
                    heard.append((event.text, now - (self._began or now)))
                self.over = event.turn_end and not self._pushed
                self._pushed, self._began, self.interim, self._guessed = False, None, "", 0.0
            elif event.kind in ("away", "back"):
                self._on_away(event.kind == "away")
            elif event.kind == "error" and event.error is not None:
                raise Lost(event.error, self.live.unwritten())
        if self.interim and not speaking and now - self._word_at > _NEVER:
            heard.append((self.interim, now - (self._began or now)))
            self.interim, self._began, self._guessed = "", None, now
        return heard

    def stop(self) -> None:
        self.live.stop()
