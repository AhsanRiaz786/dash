"""The start page: a greeting, and the three things the person most likely wants to do."""

from __future__ import annotations

import json
import sqlite3
import time
from typing import Any, Dict, List

from PySide6.QtCore import Property, QTimer, Signal, Slot

from dash_app.core import log
from dash_app.engine import guess
from dash_app.engine.meetings import WRITTEN
from dash_app.ui.bridge.base import Bridge

_log = log.get("next")
WATCHED = ("app.suggest", "profile.uses", "profile.goal", "profile.about", "notes.name", "stt.provider", "hotkey.region", "hotkey.text", "hotkey.listen")


class Next(Bridge):
    changed = Signal()

    def __init__(self, shell: Any) -> None:
        super().__init__()
        self._shell, self._settings = shell, shell.settings
        self._habits = guess.Habits(self._settings.get("app.habits"))
        self._ideas: List[guess.Idea] = []
        # A new hour changes the greeting and what fits.
        self._clock = QTimer(self, interval=10 * 60_000)
        self._clock.timeout.connect(self.refresh)
        self._clock.start()
        self._soon = QTimer(self, singleShot=True, interval=120)
        self._soon.timeout.connect(self.refresh)
        for told in (shell.models.changed, shell.models.finished, shell.notes.changed, shell.past.changed, shell.docs.changed, shell.desk.changed, shell.keys.changed):
            told.connect(self._later)
        shell.prefs.changed.connect(self._setting)
        shell.desk.pressed.connect(self.did)
        self.refresh()

    def _later(self, *_told: Any) -> None:
        if not self._soon.isActive():       # a download reports many times a second
            self._soon.start()

    def _setting(self, key: str) -> None:
        if key == "app.habits":
            self._habits = guess.Habits(self._settings.get(key))
        elif key == "app.suggest" and not self._settings.get(key):
            self._settings.set("app.habits", "")
        if key in WATCHED or key == "app.habits":
            self._soon.start()

    def _away(self) -> Dict[str, float]:
        try:
            kept = json.loads(self._settings.get("app.sent_away") or "{}")
            return {str(name): float(until) for name, until in kept.items() if float(until) > time.time()}
        except (ValueError, TypeError, AttributeError):
            return {}

    def _facts(self) -> guess.Facts:
        shell, get = self._shell, self._settings.get
        facts = guess.Facts(time.time(), goal=get("profile.goal"), about=get("profile.about"), name=get("notes.name"),
                            uses=tuple(filter(None, get("profile.uses").split(","))))
        facts.cloud_speech = shell.keys.stt_cloud
        facts.can_listen = shell.keys.stt_ready if facts.cloud_speech else shell.models.ready
        facts.files = "" if facts.can_listen else shell.models.detail
        facts.taken = "listen" in shell.desk.failed
        facts.documents = len(shell.docs.items)
        facts.keys = {name: shell.desk.pretty(get(f"hotkey.{name}")) for name in ("region", "text") if name not in shell.desk.failed and get(f"hotkey.{name}")}
        for one in shell.meetings.list():
            if one.state != WRITTEN:
                continue
            if facts.meeting is None:
                facts.meeting = (one.id, one.title or "your meeting", one.began + one.lasted)
            facts.tasks += [(one.id, place, task["text"], one.began) for place, task in enumerate(one.notes.get("tasks", [])) if task.get("mine") and not task.get("done")]
        for _chat, newest, question, used, _pinned in sorted(shell.history.chats(), key=lambda one: -one[3])[:1]:
            facts.chat = (newest, question, used)
        return facts

    @Slot()
    def refresh(self) -> None:
        try:
            found = guess.ideas(self._facts(), self._habits, self._away())
        except sqlite3.Error as error:
            _log.info("A file is busy, so the suggestions stay as they are: %s", error)
            return
        if found != self._ideas:
            self._ideas = found
        self.changed.emit()

    @Property(str, notify=changed)
    def greeting(self) -> str:
        return guess.greeting(self._settings.get("notes.name"), time.time())

    @Property("QVariant", notify=changed)
    def ideas(self) -> List[Dict[str, str]]:
        return [vars(one) for one in self._ideas]

    @Slot(str)
    def did(self, kind: str) -> None:
        """The person did this just now. Only the kind and the time are kept, and only while that is allowed."""
        if self._settings.get("app.suggest") and self._habits.add(kind, time.time()):
            self._settings.set("app.habits", self._habits.text())

    @Slot(str)
    def send_away(self, ident: str) -> None:
        self._settings.set("app.sent_away", json.dumps({**self._away(), ident: round(time.time() + guess.REST)}))
        self.refresh()
