"""Speaking into whichever app is in front, as the interface sees it."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Property, QTimer, Signal, Slot

from dash_app.core import log
from dash_app.engine.session import Session
from dash_app.engine.take import Take, microphone, trouble
from dash_app.ui.bridge.base import Bridge, problem
from dash_app.ui.bridge.coach import smooth

_log = log.get("dictate")
_COPY_FOR = 7000  # milliseconds the text can still be copied, in case the app did not take it


class Dictate(Bridge):
    """Phases: off, opening, recording, writing, and typed for a moment afterwards."""

    changed = Signal()
    level_changed = Signal()
    typed = Signal(str)       # text for the app in front
    told = Signal(str, str)   # a short message and an icon name

    def __init__(self, session: Session) -> None:
        super().__init__()
        self._session, self._take = session, Take(session)
        self._phase, self._level, self._last, self._turn = "off", 0.0, "", 0
        self.make_microphone = lambda: microphone(session.settings)
        self._watch = QTimer(self, interval=500)
        self._watch.timeout.connect(self._look)
        self._over = QTimer(self, interval=_COPY_FOR, singleShot=True)
        self._over.timeout.connect(self._forget)

    @Property(str, notify=changed)
    def phase(self) -> str:
        return self._phase

    @Property(bool, notify=changed)
    def on(self) -> bool:
        return self._phase in ("opening", "recording")

    @Property(float, notify=level_changed)
    def level(self) -> float:
        return self._level

    @Property(str, notify=changed)
    def last(self) -> str:
        return self._last

    def _set(self, phase: str) -> None:
        self._phase = phase
        (self._watch.start if phase == "recording" else self._watch.stop)()
        (self._over.start if phase == "typed" else self._over.stop)()
        if phase != "typed":
            self._last = ""
        if phase != "recording":
            self._heard(0.0)
        self.changed.emit()

    def _forget(self) -> None:
        if self._phase == "typed":
            self._set("off")

    def _heard(self, level: float) -> None:
        self._level = smooth(self._level, level) if self._phase == "recording" else 0.0
        self.level_changed.emit()

    @Slot()
    def toggle(self) -> None:
        if self._phase == "recording":
            self.finish()
        elif self._phase == "opening":
            self.cancel()
        elif self._phase in ("off", "typed"):
            self._start()

    def _start(self) -> None:
        missing = trouble(self._session.settings)
        if missing:
            self.told.emit(f"{missing['title']} {missing['fix']}", "mic-off")
            return
        self._turn += 1
        turn = self._turn
        self._set("opening")

        def wanted() -> bool:
            return turn == self._turn and self._phase == "opening"

        def work() -> bool:
            self._session.look_around()
            return self._take.start(self.make_microphone(), lambda level: self.later(self._heard, level), wanted)

        def started(on: bool) -> None:
            if on and wanted():
                self._set("recording")
            elif on:
                self.run(self._take.drop)

        self.run(work, started, lambda error: self._failed(turn, error))

    def _failed(self, turn: int, error: Exception) -> None:
        if turn == self._turn:
            what = problem(error)
            self._set("off")
            self.told.emit(f"{what['title']} {what['fix']}".strip(), "mic-off")

    def _look(self) -> None:
        self._take.expect(self._session.names())
        if self._take.full or self._take.lost:  # what was said so far still counts
            self.finish()

    @Slot()
    def finish(self) -> None:
        """Stop and write it into the app in front."""
        if self._phase != "recording":
            return
        turn = self._turn
        self._set("writing")

        def wrote(text: str) -> None:
            if turn != self._turn:
                return
            if not text:
                self._set("off")
                self.told.emit("Dash didn't catch that. Speak a little closer.", "mic")
                return
            self._last = text
            self._set("typed")
            self.typed.emit(text + " ")  # ready for the next sentence

        self.run(self._take.finish, wrote, lambda error: self._failed(turn, error))

    @Slot()
    def cancel(self) -> None:
        """Forget what was said."""
        if self._phase == "off":
            return
        self._turn += 1
        self._set("off")
        self.run(self._take.drop)

    def close(self) -> None:
        """Dash is leaving, so wait until the microphone is free."""
        self._turn += 1
        self._set("off")
        self._take.drop()
