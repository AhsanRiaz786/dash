"""New versions: looking for them, fetching them, and what the screens say about it."""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Property, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices

from dash_app.core import log, updates
from dash_app.system import updating
from dash_app.ui.bridge.base import Bridge

_log = log.get("updates")
_FIRST, _DAY = 12_000, 24 * 60 * 60 * 1000


class Updates(Bridge):
    changed = Signal()
    leave = Signal()         # Dash may close now, the new version is ready to go in
    told = Signal(str, str)  # an answer to someone who asked

    def __init__(self, settings) -> None:
        super().__init__()
        self._settings = settings
        self._notice: Optional[updates.Notice] = None
        self._file: Optional[Path] = None
        self._state, self._part, self._shown = "idle", 0.0, 0.0
        self._now = self._later = self._ending = False
        self._cancel = threading.Event()
        self._able = bool(updates.host()) and updating.possible()
        settings.on_change(lambda key, value: self.later(self._switched, value) if key == "app.updates" else None)
        self._daily = QTimer(self, interval=_DAY)
        self._daily.timeout.connect(self.look)
        if updates.host():
            self._daily.start()
            QTimer.singleShot(_FIRST, self, self.look)

    # -- what the screens see ---------------------------------------------------

    @Property(bool, constant=True)
    def possible(self) -> bool:
        """Dash looks for new versions at all. Not when it runs from its source code."""
        return bool(updates.host())

    @Property(bool, notify=changed)
    def able(self) -> bool:
        """Dash can put the new version in by itself. Otherwise its button leads to the website."""
        return self._able and bool(self._notice and self._notice.url) and updates.tries(self._notice.version) < 2

    @Property(str, notify=changed)
    def state(self) -> str:
        """idle, looking, newest, offered, loading, ready or failed"""
        return self._state

    @Property(str, notify=changed)
    def version(self) -> str:
        return self._notice.version if self._notice else ""

    @Property(str, notify=changed)
    def title(self) -> str:
        return self._notice.title if self._notice else ""

    @Property(str, notify=changed)
    def text(self) -> str:
        return self._notice.text if self._notice else ""

    @Property(float, notify=changed)
    def part(self) -> float:
        return self._shown

    @Property(bool, notify=changed)
    def busy(self) -> bool:
        """Someone pressed Update now, and it is on its way."""
        return self._now

    @Property(bool, notify=changed)
    def must(self) -> bool:
        return bool(self._notice and self._notice.must)

    @Property(bool, notify=changed)
    def card(self) -> bool:
        """Time for the small card: never for a quiet update, and only once the file is here if it comes by itself."""
        return self.waits and not self._later

    @Property(bool, notify=changed)
    def waits(self) -> bool:
        """The button in the menu is there. It stays after Later, until the new version is in."""
        if not self._notice or self._notice.quiet or self._notice.must:
            return False
        return self._now or self._state in ("ready", "failed") or (
            self._state in ("offered", "looking") and not self._alone())

    # -- what happens -------------------------------------------------------------

    def _alone(self) -> bool:
        return self.able and self._settings.get("app.updates")

    def _set(self, state: str) -> None:
        self._state = state
        self.changed.emit()

    def _switched(self, on: bool) -> None:
        if on and self._state == "offered":
            self._offer()
        self.changed.emit()

    @Slot()
    def look(self) -> None:
        if updates.host() and self._state not in ("looking", "loading", "ready"):
            self._set("looking")
            self.run(updates.look, self._found, self._not_found)

    @Slot()
    def ask(self) -> None:
        """Someone wants to know now, so they get an answer whatever it is."""
        self._later = False
        self._asked = True
        if self._state in ("loading", "ready"):
            self.changed.emit()
        self.look()

    _asked = False

    def _answer(self, text: str, icon: str) -> None:
        if self._asked:
            self.told.emit(text, icon)
        self._asked = False

    def _found(self, notice: Optional[updates.Notice]) -> None:
        self._notice = notice
        if not notice:
            updates.tidy()
            self._set("newest")
            return self._answer("You have the newest Dash.", "check")
        self._asked = False
        _log.info("Version %s is out", notice.version)
        self._offer()

    def _not_found(self, error: Exception) -> None:
        # Offline, or a file nobody signed. Dash goes on as it is, and nobody is ever locked out by it.
        _log.info("No news about versions: %s", type(error).__name__)
        self._set("offered" if self._notice else "idle")
        self._answer("Dash could not look for a new version. Check your connection.", "triangle-alert")

    def _offer(self) -> None:
        self._set("offered")
        if self._alone():
            self._fetch()

    def _fetch(self) -> None:
        notice = self._notice
        self._part = self._shown = 0.0
        self._cancel.clear()
        self._set("loading")

        def on_part(part: float) -> None:
            if part - self._part >= 0.01 or part >= 1:  # a hundred steps are enough for a line
                self._part = part
                self.later(self._step, part)

        def work() -> Path:
            file = updates.fetch(notice, self._cancel, on_part)
            return updating.unpack(file, notice.version) if file.suffix == ".dmg" else file

        self.run(work, self._here, self._broken)

    def _step(self, part: float) -> None:
        self._shown = part
        self.changed.emit()

    def _here(self, file: Path) -> None:
        self._file = file
        self._set("ready")
        if self._now:
            self.leave.emit()

    def _broken(self, error: Exception) -> None:
        _log.warning("The new version did not arrive: %s", type(error).__name__)
        self._now = False
        self._set("failed")

    @Slot()
    def go(self) -> None:
        """Update now."""
        if not self.able:
            QDesktopServices.openUrl(QUrl(updates.PAGE))
            return
        self._now = True
        if self._state == "ready":
            self.changed.emit()
            self.leave.emit()
        elif self._state != "loading":
            self._fetch()
        else:
            self.changed.emit()

    @Slot()
    def not_now(self) -> None:
        """Quiet until Dash opens the next time. The new version still goes in when Dash closes."""
        self._later = True
        self.changed.emit()

    # -- the end of Dash ------------------------------------------------------------

    def signing_out(self) -> None:
        """The computer is about to turn off. An installer that is cut short would leave half a Dash.

        A Mac says this every time Dash closes, and there the swap is only a change of names."""
        self._ending = sys.platform != "darwin"

    def stop(self) -> None:
        self._daily.stop()
        self._cancel.set()

    def finish(self) -> None:
        """Called when everything of this Dash is closed."""
        if self._state != "ready" or self._ending or not (self._now or self._settings.get("app.updates")):
            return
        notice, file = self._notice, self._file
        if not self.able or file.is_file() and not updates.whole(file, notice):
            return
        updates.tried(notice.version)
        try:
            updating.install(file, again=self._now)
        except OSError as error:
            _log.warning("The new version could not be installed: %s", type(error).__name__)
