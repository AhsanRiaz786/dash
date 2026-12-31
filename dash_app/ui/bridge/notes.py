"""Meetings and what came out of them, as the interface sees them."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List

from PySide6.QtCore import Property, QTimer, QUrl, Signal, Slot

from dash_app.core import log, store
from dash_app.engine import minutes
from dash_app.engine.meetings import WRITTEN, Meeting, Meetings
from dash_app.engine.notetaker import NoteTaker
from dash_app.ui.bridge.base import Bridge, problem

_log = log.get("notes")


def _day(moment: float) -> str:
    then, today = time.localtime(moment), time.localtime()
    if then[:3] == today[:3]:
        return "Today"
    if then[:3] == time.localtime(time.time() - 86_400)[:3]:
        return "Yesterday"
    return f"{time.strftime('%A', then)} {then.tm_mday} {time.strftime('%B' if then.tm_year == today.tm_year else '%B %Y', then)}"


class Notes(Bridge):
    changed = Signal()
    tick = Signal()                 # the clock of the meeting that is going on
    noted = Signal(int, str, int)   # finished: number, title, and how many tasks are the person's
    failed = Signal(str)

    def __init__(self, meetings: Meetings, taker: NoteTaker) -> None:
        super().__init__()
        self._meetings, self._taker = meetings, taker
        self._found: List[Meeting] = []
        self._old = True
        self._clock = QTimer(self, interval=1000)
        self._clock.timeout.connect(self.tick.emit)

    def receive(self, name: str, value: Any) -> None:
        """From any thread."""
        def show(_value: Any) -> None:
            if name == "noted":
                self.noted.emit(value["id"], value["title"], value["mine"])
            self.refresh()

        self.later(show)

    @Slot()
    def refresh(self) -> None:
        self._old = True
        if self._taker.taking != self._clock.isActive():
            self._clock.start() if self._taker.taking else self._clock.stop()
        self.changed.emit()
        self.tick.emit()

    def _all(self) -> List[Meeting]:
        if self._old:
            try:
                self._found, self._old = self._meetings.list(), False
            except sqlite3.Error as error:
                _log.warning("The meetings could not be read: %s", error)
        return self._found

    @Property(bool, notify=changed)
    def taking(self) -> bool:
        return self._taker.taking

    @Property(str, notify=tick)
    def lasted(self) -> str:
        talk = self._taker.talk
        return minutes.clock(talk.lasted) if talk else ""

    @Property(bool, notify=tick)
    def alone(self) -> bool:
        """The person's own microphone could not be heard."""
        talk = self._taker.talk
        return bool(talk and talk.alone)

    @staticmethod
    def _entry(one: Meeting, item: Dict[str, Any], at: int) -> Dict[str, Any]:
        return {"at": at, "text": item["text"], "who": item.get("who", ""), "mine": item.get("mine", False),
                "due": item.get("due", ""), "done": item.get("done", False), "sure": item["sure"],
                "said": {**item["said"], "time": minutes.clock(item["said"]["at"])} if item["said"] else None}

    @Property("QVariant", notify=changed)
    def items(self) -> List[Dict[str, Any]]:
        out = []
        for one in self._all():
            if self._taker.taking and one.id == self._taker.current:
                continue
            written, trouble = one.state == WRITTEN, self._taker.problems.get(one.id)
            made = {kind: [self._entry(one, item, n) for n, item in enumerate(one.notes.get(kind, []))]
                    for kind in ("tasks", "decisions", "open")} if written else {"tasks": [], "decisions": [], "open": []}
            out.append({"id": one.id, "title": one.title or "Meeting", "gist": one.notes.get("gist", ""),
                        "day": _day(one.began), "time": time.strftime("%H:%M", time.localtime(one.began)),
                        "began": one.began, "lasted": one.lasted, "minutes": max(1, round(one.lasted / 60)), "written": written,
                        "writing": one.id in self._taker.writing, "problem": problem(trouble) if trouble else None,
                        "alone": bool(one.notes.get("alone")), **made})
        return out

    @Property("QVariant", notify=changed)
    def mine(self) -> List[Dict[str, Any]]:
        """What the person still has to do, from every meeting."""
        return [{**self._entry(one, item, n), "id": one.id, "from": f"{one.title}, {_day(one.began)}"}
                for one in self._all() if one.state == WRITTEN
                for n, item in enumerate(one.notes["tasks"]) if item["mine"] and not item.get("done")]

    @Slot(int, int, bool)
    def done(self, ident: int, at: int, done: bool) -> None:
        self._change(lambda: self._meetings.done(ident, at, done))

    @Slot(int)
    def write(self, ident: int) -> None:
        self._taker.write(ident)

    @Slot(int, result=str)
    def text(self, ident: int) -> str:
        """To paste somewhere else."""
        one = next((one for one in self._all() if one.id == ident), None)
        return minutes.as_text(one.title, one.notes) if one and one.state == WRITTEN else ""

    @Slot(int, result="QVariant")
    def lines(self, ident: int) -> List[Dict[str, Any]]:
        """What was said, for the page of one meeting. All of them together would hold up the list."""
        one = next((one for one in self._all() if one.id == ident), None)
        return [{"time": minutes.clock(line["at"]), "me": line["who"] == minutes.ME, "text": line["text"]}
                for line in one.notes.get("lines", [])] if one and one.state == WRITTEN else []

    @Slot(str, result="QVariant")
    def matching(self, words: str) -> List[int]:
        """The numbers of the meetings in which all these words occur, also in what was said."""
        asked, out = store.fold(words).split(), []
        for one in self._all():
            text = f"{one.title} {_day(one.began)}"
            if one.state == WRITTEN:
                text += f" {minutes.as_text(one.title, one.notes)} {minutes.transcript(one.notes)}"
            text = store.fold(text)
            if all(word in text for word in asked):
                out.append(one.id)
        return out

    @Slot(int, result=str)
    def transcript(self, ident: int) -> str:
        one = next((one for one in self._all() if one.id == ident), None)
        return minutes.transcript(one.notes) if one and one.state == WRITTEN else ""

    @Slot(int, QUrl, result=bool)
    def save(self, ident: int, url: QUrl) -> bool:
        """The notes and the transcript in one text file."""
        one = next((one for one in self._all() if one.id == ident), None)
        if one is None or one.state != WRITTEN:
            return False
        try:
            Path(url.toLocalFile()).write_text(minutes.as_text(one.title, one.notes, whole=True) + "\n", encoding="utf-8")
        except OSError as error:
            _log.warning("The notes could not be saved: %s", error)
            return False
        return True

    @Slot(int)
    def remove(self, ident: int) -> None:
        self._taker.drop(ident)
        self._change(lambda: self._meetings.remove(ident))

    @Slot(result=bool)
    def clear(self) -> bool:
        """Everything, also what is being heard right now."""
        for one in list(self._taker.writing):
            self._taker.drop(one)
        self._taker.forget()
        try:
            self._meetings.clear()
        except (sqlite3.Error, OSError) as error:
            _log.warning("The meetings could not be deleted: %s", error)
            self.refresh()
            return False
        self.refresh()
        return True

    def _change(self, work: Any) -> None:
        def refused(error: Exception) -> None:
            _log.warning("The meetings could not be changed: %s", error)
            self.failed.emit("Dash could not change its file of meetings")
            self.refresh()

        self.run(work, lambda _value: self.refresh(), refused)
