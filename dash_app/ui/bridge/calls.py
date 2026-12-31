"""Notices that a call began or ended, and offers what fits. It never starts anything by itself."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

from PySide6.QtCore import Property, QTimer, Signal, Slot

from dash_app.system import calls
from dash_app.ui.bridge.base import Bridge

EVERY = 3000      # milliseconds between two looks
STAYS = 40.0      # seconds an offer waits for an answer
QUIET = 20.0      # so long without the microphone ends a call. Some apps let go of it for a moment.
OVER = 45.0       # and so long before Dash asks whether to stop
LATER = 1800.0    # after a no, the same app is left alone for this long


class Calls(Bridge):
    changed = Signal()

    def __init__(self, settings, live, dictate) -> None:
        super().__init__()
        self._settings, self._live, self._dictate = settings, live, dictate
        self._clock = time.monotonic
        self._call: Optional[calls.Place] = None
        self._since = self._shown = 0.0
        self._gone: Optional[float] = None
        self._answered = self._along = False      # the person decided about this call; Dash listens to it
        self._no: Dict[str, float] = {}
        self._offer: Dict[str, Any] = {}
        self._looking = False
        self._timer = QTimer(self, interval=EVERY)
        self._timer.timeout.connect(self._look)
        settings.on_change(lambda key, _value: self.later(self._switch) if key == "calls.notice" else None)
        live.state_changed.connect(self._listening)
        self._switch()

    def _switch(self, _value: Any = None) -> None:
        if self._settings.get("calls.notice"):
            self._timer.start()
        else:
            self._timer.stop()
            self._call, self._gone = None, None
            self._say({})

    def stop(self) -> None:
        self._timer.stop()

    def _look(self) -> None:
        # While Dash itself has the microphone open, an older Mac cannot tell the two apart.
        if self._looking or self._dictate.phase != "off":
            return
        self._looking = True

        def seen(found: Any) -> None:
            self._looking = False
            if found is not None and self._timer.isActive():
                self.seen(*found)

        self.run(calls.look, seen, lambda _error: seen(None))

    def seen(self, users: list, titles: list = ()) -> None:
        now, place = self._clock(), calls.place(users, titles)
        if place and (self._call is None or place.name != self._call.name):
            self._call, self._since, self._gone, self._along = place, now, None, self._live.on
            self._answered = self._live.on or now - self._no.get(place.name, -LATER) < LATER
            self._say({})
        elif place:
            self._call, self._gone = place, None      # by now its window may show which site it is
            if self._offer.get("kind") == "over":
                self._say({})
        elif self._call:
            self._gone = now if self._gone is None else self._gone
            away = now - self._gone
            if self._along and self._live.on:
                if away >= OVER and not self._offer:
                    self._shown = now
                    self._say({"kind": "over", "text": "Is the call over?"})
            elif away >= QUIET:
                self._call, self._gone = None, None
                self._say({})
        if self._offer and now - self._shown >= STAYS:
            if self._offer["kind"] == "over":
                self._along = False      # it goes on listening, and does not ask again
            self._answered = True
            self._say({})
        if self._call and self._gone is None and not self._answered and not self._offer and now - self._since >= self._call.wait:
            self._shown = now
            self._say({"kind": "call", "text": self._call.text})

    def _listening(self) -> None:
        if self._live.on:
            if self._call:
                self._answered = self._along = True
            if self._offer.get("kind") == "call":
                self._say({})
        elif self._offer.get("kind") == "over":
            self._say({})

    def _say(self, offer: Dict[str, Any]) -> None:
        if offer != self._offer:
            self._offer = offer
            self.changed.emit()

    @Property("QVariant", notify=changed)
    def offer(self) -> Dict[str, Any]:
        """Empty, or `kind` (call, over) and `text`."""
        return self._offer

    @Slot()
    def accept(self) -> None:
        kind = self._offer.get("kind")
        self._say({})
        if kind == "call" and not self._live.on or kind == "over" and self._live.on:
            self._live.toggle()

    @Slot()
    def dismiss(self) -> None:
        kind = self._offer.get("kind")
        if kind == "over":
            self._along = False
        elif kind and self._call:
            self._answered, self._no[self._call.name] = True, self._clock()
        self._say({})
