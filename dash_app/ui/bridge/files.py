"""Speech files, documents and history, as the interface sees them."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from PySide6.QtCore import Property, QTimer, QUrl, Signal, Slot

from dash_app.core import log, paths, store
from dash_app.core.address import at_home, server
from dash_app.engine import catalog, documents, download, practice
from dash_app.engine.history import History, Memory
from dash_app.engine.library import Library, Removed
from dash_app.engine.providers import NAMES
from dash_app.ui.bridge.base import Bridge, problem

PAGE = 80  # answers the history shows at once

_log = log.get("files")


class Models(Bridge):
    """The one download Dash needs. It begins only when the person asks for it, and what was asked for
    is remembered: a download that was cut off carries on by itself the next time Dash opens."""

    changed = Signal()
    finished = Signal()

    def __init__(self, settings) -> None:
        super().__init__()
        self._settings = settings
        self._cancel: Optional[threading.Event] = None
        self._done, self._total, self._problem = 0, 0, None
        self._shown = 0.0
        self._line = threading.Lock()  # a paused download may still be waiting for the network

    def _wanted(self) -> tuple:
        return catalog.needed(self._settings.get("audio.model"))

    def _missing(self) -> list:
        return [model for model in self._wanted() if not model.ready]

    @Property(bool, notify=changed)
    def ready(self) -> bool:
        return not self._missing()

    @Property(bool, notify=changed)
    def busy(self) -> bool:
        return self._cancel is not None

    @property
    def _asked(self) -> bool:
        """The person asked for exactly these files, and they are not all here yet."""
        return self._settings.get("audio.download") == self._settings.get("audio.model")

    @Property(bool, notify=changed)
    def paused(self) -> bool:
        """Asked for, not finished, and not running: it can carry on where it stopped."""
        return self._cancel is None and self._asked and not self.ready

    @Property(float, notify=changed)
    def progress(self) -> float:
        if self._cancel:
            return self._done / self._total if self._total else 0.0
        missing = self._missing()
        return sum(m.arrived for m in missing) / sum(m.size for m in missing) if missing else 1.0

    @Property(str, notify=changed)
    def detail(self) -> str:
        """What is here of the whole once it was asked for, "120 of 239 MB". Before that only what it weighs."""
        missing = self._missing()
        total = self._cancel and self._total or sum(model.size for model in missing)
        done = self._done if self._cancel else sum(model.arrived for model in missing)
        return f"{done / 1e6:.0f} of {total / 1e6:.0f} MB" if self._cancel or done or self._asked else f"{total / 1e6:.0f} MB"

    @Property(float, notify=changed)
    def megabytes(self) -> float:
        """What the whole download weighs, finished or not."""
        return sum(model.size for model in self._wanted()) / 1e6

    @Property("QVariant", notify=changed)
    def problem(self) -> Any:
        return self._problem

    @Property("QVariant", notify=changed)
    def speech(self) -> List[dict]:
        return [{"id": m.id, "label": m.label, "detail": m.detail, "ready": m.ready,
                 "size": f"{m.size / 1e6:.0f} MB"} for m in catalog.SPEECH.values()]

    @Slot()
    def refresh(self) -> None:
        self.changed.emit()

    @Slot(result=bool)
    def carry_on(self) -> bool:
        """Dash was closed in the middle of it. Never begins what nobody asked for, or what was paused."""
        if not self.paused or self._settings.get("audio.download_paused"):
            return False
        self.start()
        return True

    @Slot()
    def start(self) -> None:
        """The person asks for the files, or asks to go on."""
        if self._cancel is not None:
            return
        self._settings.update({"audio.download": self._settings.get("audio.model"), "audio.download_paused": False})
        cancel, missing = threading.Event(), self._missing()
        self._cancel = cancel
        self._done, self._total = sum(m.arrived for m in missing), sum(m.size for m in missing)
        self._problem = None
        self.changed.emit()

        def progress(done: int, total: int) -> None:
            if cancel.is_set():
                return
            if time.monotonic() - self._shown > 0.1 or done == total:
                self._shown = time.monotonic()
                self.later(self._moved, (done, total))

        def failed(error: Exception) -> None:
            if self._cancel is cancel:
                self._cancel, self._problem = None, problem(error)
                self.changed.emit()

        def work() -> None:
            with self._line:
                download.download(missing, progress, cancel)

        self.run(work, lambda _v: self._ended() if self._cancel is cancel else None, failed)

    def _moved(self, amounts: tuple) -> None:
        if self._cancel is not None:
            self._done, self._total = amounts
            self.changed.emit()

    def _ended(self) -> None:
        self._cancel = None
        self._settings.set("audio.download", "")
        self.changed.emit()
        self.finished.emit()

    def stop(self) -> None:
        """Dash closes. It carries on by itself the next time."""
        if self._cancel is not None:
            self._cancel.set()
            self._cancel = None
            self.changed.emit()

    @Slot()
    def pause(self) -> None:
        """At once, whatever the network is doing. What arrived is kept, and it waits for the person."""
        self._settings.set("audio.download_paused", True)
        self.stop()

    @Slot()
    def cancel(self) -> None:
        """Not wanted any more: what arrived so far goes as well, and nothing begins by itself."""
        self._settings.update({"audio.download": "", "audio.download_paused": False})
        self._problem = None
        self.stop()

        def work() -> None:
            with self._line:  # a part can go only when nobody writes to it
                if not self._settings.get("audio.download"):
                    download.drop_parts(self._wanted())

        self.run(work, lambda _v: self.changed.emit())
        self.changed.emit()


class Docs(Bridge):
    """Files wait in line, and also for the download that reading them needs."""

    changed = Signal()
    told = Signal(str)  # something that went well, in words to show
    moved = Signal()  # only how far the reading is, which must not draw the list again

    def __init__(self, library: Library, models: Models) -> None:
        super().__init__()
        self._library, self._models = library, models
        self._queue: List[Tuple[Path, str]] = self._left()
        self._reading: List[Tuple[Path, str]] = []
        self._cancel = threading.Event()
        self._busy, self._progress, self._problem = "", 0.0, None
        self._turned_down: List[Tuple[str, Exception]] = []  # files that were not added, until the note is closed
        models.finished.connect(self._next)
        QTimer.singleShot(0, self._next)

    @staticmethod
    def _left() -> List[Tuple[Path, str]]:
        """What was still waiting when Dash closed. Looking for the files can take long on a network,
        so that is left to the reading, which also says when one is gone."""
        try:
            kept = json.loads(paths.waiting_file().read_text(encoding="utf-8"))
            return [(Path(file), str(kind)) for file, kind in kept]
        except (OSError, ValueError, TypeError):
            return []

    def _wait(self, queue: List[Tuple[Path, str]]) -> bool:
        """Note what is not finished, so that quitting loses nothing. False when that failed."""
        self._queue = queue
        left = [*self._reading, *(one for one in queue if one not in self._reading)]
        try:
            if left:
                paths.waiting_file().write_text(
                    json.dumps([(str(file), kind) for file, kind in left]), encoding="utf-8")
            else:
                paths.waiting_file().unlink(missing_ok=True)
        except OSError as error:
            _log.warning("The waiting files could not be noted: %s", error)
            return False
        return True

    def _read(self, job: Tuple[Path, str]) -> None:
        """One file is finished, or was refused."""
        if job in self._reading:
            self._reading.remove(job)
            self._wait(self._queue)
        self.changed.emit()

    @Property("QVariant", notify=changed)
    def items(self) -> List[dict]:
        return [{"id": d.id, "name": d.name, "kind": d.kind,
                 "added": time.strftime("%d %b %Y", time.localtime(d.added))}
                for d in self._library.list()]

    @Property("QVariant", constant=True)
    def types(self) -> List[str]:
        return list(documents.TYPES)

    @Property("QVariant", notify=changed)
    def waiting(self) -> List[str]:
        """Names of files that Dash reads as soon as it can."""
        return [file.name for file, _kind in self._queue]

    @Property(str, notify=changed)
    def busy(self) -> str:
        return self._busy

    @Property(float, notify=moved)
    def progress(self) -> float:
        return self._progress

    @Property("QVariant", notify=changed)
    def problem(self) -> Any:
        return self._problem

    @Slot("QVariantList")
    def add(self, urls: list) -> None:
        self.add_as(urls, "")

    @Slot("QVariantList", str)
    def add_as(self, urls: list, kind: str) -> None:
        """`kind` is what the person says the files are. Without it, Dash sees when it reads them."""
        refused, queue = [], list(self._queue)
        for url in map(QUrl, urls):
            if not url.isLocalFile():
                refused.append((url.host() or "That", documents.DocumentError(
                    "This is a link, not a file. Save the page or the file first, then add it.")))
                continue
            path = url.toLocalFile()
            away = server(path)
            if away and not at_home(away):  # only asking for it would introduce the person there
                refused.append((url.fileName(), documents.DocumentError(
                    f"This file lies on {away}, a server Dash does not know. Copy it to this computer first.")))
                continue
            file = Path(path)
            try:
                documents.check(file)
                if kind:
                    queue = [one for one in queue if one[0] != file]
                if not any(one[0] == file for one in queue):
                    queue.append((file, kind))
            except documents.DocumentError as error:
                refused.append((file.name, error))
        self._turn_down(refused, [QUrl(url).fileName() for url in urls])
        self._wait(queue)
        self.changed.emit()
        self._next()

    def _turn_down(self, refused: List[Tuple[str, Exception]], tried: Sequence[str] = ()) -> None:
        """Add to the note what was not added, so that a later file never hides an earlier one.

        A file that is tried once more leaves the note."""
        known = {*tried, *(name for name, _error in refused)}
        self._turned_down = [one for one in self._turned_down if one[0] not in known] + refused
        self._problem = _refused(self._turned_down)

    @Slot()
    def _next(self) -> None:
        if self._busy or not self._queue or not catalog.UNDERSTANDING.ready:
            return
        jobs = self._queue
        self._reading = list(jobs)
        self._wait([])

        def work(step: Callable[[float], None]) -> list:
            refused = []
            for number, (file, kind) in enumerate(jobs):
                try:
                    if self._library.add(file, kind,
                                         lambda part, n=number: step((n + part) / len(jobs))).renewed:
                        self.later(self.told.emit, f"The new {file.name} took the place of the old one")
                except documents.Stopped:
                    raise
                except Removed:
                    pass
                except Exception as error:
                    refused.append((file.name, error))
                self.later(self._read, (file, kind))
            return refused

        self._work(jobs[0][0].name if len(jobs) == 1 else f"{len(jobs)} files", work)

    def _work(self, label: str, work: Callable) -> None:
        cancel = self._cancel = threading.Event()
        self._busy, self._progress = label, 0.0
        self.changed.emit()
        self.moved.emit()
        told = [0.0]

        def step(part: float) -> None:
            if cancel.is_set():
                raise documents.Stopped
            if time.monotonic() - told[0] > 0.1:  # a file can have a thousand pages
                told[0] = time.monotonic()
                self.later(self._step, part)

        def ended(result: Any) -> None:
            self._busy, self._reading = "", []
            self._wait(self._queue)
            if isinstance(result, list) and result:
                self._turn_down(result)
            elif isinstance(result, Exception) and not isinstance(result, documents.Stopped):
                self._problem = problem(result)
            self.changed.emit()
            self._next()

        self.run(lambda: work(step), ended, ended)

    def _step(self, part: float) -> None:
        self._progress = part
        self.moved.emit()

    @Slot()
    def cancel(self) -> None:
        """Stop reading. Files that are finished stay."""
        self._cancel.set()

    @Slot()
    def forget_waiting(self) -> None:
        self._wait([])
        self.changed.emit()

    @Slot(str, str)
    def sort(self, ident: str, kind: str) -> None:
        """Say what a file is, when Dash guessed wrong."""
        try:
            self._library.set_kind(ident, kind)
        except sqlite3.Error as error:
            _log.warning("A document could not be changed: %s", error)
            self._problem = {"title": "That could not be saved", "kind": "document",
                             "fix": "Another program is using the file. Close it and try again."}
        self.changed.emit()

    @Slot(str, result=bool)
    def remove(self, ident: str) -> bool:
        return self._delete(lambda: self._library.remove(ident))

    @Slot(result=bool)
    def clear(self) -> bool:
        """Everything Dash keeps of them, also in a damaged file that was set aside."""
        def work() -> None:
            self._library.clear()
            store.drop_damaged(paths.data_dir(), paths.database_file().stem)

        self._cancel.set()  # also what is being read right now
        self._reading = []
        forgotten = self._wait([])
        return self._delete(work) and forgotten

    def _delete(self, work: Callable[[], None]) -> bool:
        done = False
        try:
            work()
            done = True
        except (sqlite3.Error, OSError) as error:
            _log.warning("A document could not be deleted: %s", error)
            self._problem = {"title": "Not everything could be deleted", "kind": "document",
                             "fix": "Another program is using the file. Close it and try again."}
        self.changed.emit()
        return done

    @Slot()
    def reindex(self) -> None:
        if not self._busy:
            self._work("your documents", lambda step: self._library.reindex(step))

    @Slot()
    def dismiss(self) -> None:
        self._problem, self._turned_down = None, []
        self.changed.emit()


def _refused(files: List[Tuple[str, Exception]]) -> Any:
    """Name each file that was left out, and why."""
    if not files:
        return None
    reasons = [getattr(error, "message", "Something went wrong with it.") for _name, error in files]
    if len(files) == 1:
        return {"title": f"{files[0][0]} was not added", "fix": reasons[0], "kind": "document"}
    lines = [f"{name}: {why}" for (name, _error), why in zip(files[:4], reasons)]
    if len(files) > 4:
        lines.append(f"And {len(files) - 4} more.")
    return {"title": f"{len(files)} files were not added", "kind": "document", "fix": "\n".join(lines)}


def _day(when: time.struct_time) -> str:
    written, today = time.strftime("%Y%j", when), time.strftime("%Y%j")
    return "Today" if written == today else time.strftime("%d %B" if written[:4] == today[:4] else "%d %B %Y", when)


class Past(Bridge):
    """History, newest first."""

    changed = Signal()
    removed = Signal(int, str)  # an answer that was deleted, with its text
    cleared = Signal()
    failed = Signal(str)

    def __init__(self, history: History, memory: Memory) -> None:
        super().__init__()
        self._history, self._memory = history, memory
        self._words, self._source, self._saved, self._limit = "", "", False, PAGE
        self._opened = -1  # the answer that is unfolded
        self._gone: Dict[int, Any] = {}  # deleted a moment ago, by number
        self._owed: List[Any] = []       # to be put back as soon as the file is free
        self._paying = threading.Lock()
        self._restored = 0
        self._found: List[Any] = []
        self._chats: List[dict] = []
        self._chats_old = True
        self._old = True     # something changed since `_found` was read
        self._stuck = False  # the file was busy when Dash wanted to read it
        self._retry = QTimer(self, singleShot=True, interval=3000)
        self._retry.timeout.connect(self._again)
        self._later = QTimer(self, singleShot=True, interval=3000)
        self._later.timeout.connect(self._pay_later)

    @Slot()
    def refresh(self) -> None:
        """Read the file again. What is on the page asks at the moment of the signal, so this comes first."""
        self._old = self._old or not self._stuck
        self._chats_old = True
        self.changed.emit()

    def _again(self) -> None:
        """Look in the background until the file is free."""
        def free(_rows: Any) -> None:
            self._stuck = False
            self.refresh()

        self.run(lambda: self._history.find(limit=1), free, lambda _error: self._retry.start())

    @Property(bool, notify=changed)
    def stuck(self) -> bool:
        self._find()
        return self._stuck or bool(store.closed)

    def _find(self) -> List[Any]:
        """One more than `items` shows, read once per change. The last known while the file is busy."""
        if self._old:
            self._old = False
            try:
                self._found = self._history.find(self._words, self._source, self._saved, self._limit + 1)
            except sqlite3.Error as error:
                _log.warning("The history could not be read: %s", error)
                self._stuck = True
                self._retry.start()
        return self._found

    @Property(int, notify=changed)
    def back(self) -> int:
        """The answer that was put back a moment ago, until `settled`."""
        return self._restored

    @Slot()
    def settled(self) -> None:
        self._restored = 0

    @Property("QVariant", notify=changed)
    def items(self) -> List[dict]:
        out = []
        for e in self._find()[:self._limit]:
            when = time.localtime(e.asked)
            parts = practice.recall(e.answer) if e.source == "practice" else None
            out.append({"id": e.id, "question": e.question, "source": e.source, "parts": parts,
                        "answer": practice.readable(e.answer) if parts else e.answer,
                        "provider": NAMES.get(e.provider, e.provider), "saved": e.saved, "day": _day(when),
                        "time": time.strftime("%H:%M", when), "seconds": round(e.seconds, 1)})
        return out

    @Property("QVariant", notify=changed)
    def chats(self) -> List[dict]:
        """The conversations, each with the number of its newest answer. The last known while the file is busy."""
        if not self._chats_old:
            return self._chats
        self._chats_old = False
        try:
            self._chats = [{"id": ident, "chat": chat, "title": title, "pinned": bool(pinned)}
                           for chat, ident, title, _used, pinned in self._history.chats()]
        except sqlite3.Error as error:
            _log.warning("The conversations could not be read: %s", error)
        return self._chats

    @Slot(int, str)
    def name_chat(self, ident: int, name: str) -> None:
        """An empty name gives the first question back."""
        self._change(lambda: self._history.label(ident, name=name))

    @Slot(int, bool)
    def pin_chat(self, ident: int, pinned: bool) -> None:
        self._change(lambda: self._history.label(ident, pinned=pinned))

    @Slot(int)
    def remove_chat(self, ident: int) -> None:
        """The whole conversation that this answer belongs to."""
        try:
            entries = self._history.conversation(ident)
        except sqlite3.Error as error:
            self._refused(error)
            return
        for entry in entries:
            self.remove(entry.id)

    @Property("QVariant", notify=changed)
    def looking(self) -> dict:
        """What the page was looking for. It is the same after a look at another page."""
        return {"words": self._words, "source": self._source, "saved": self._saved, "open": self._opened}

    @Slot(int)
    def opened(self, ident: int) -> None:
        self._opened = ident

    @Property(bool, notify=changed)
    def filtered(self) -> bool:
        return bool(self._words or self._source or self._saved)

    @Property(bool, notify=changed)
    def more(self) -> bool:
        """Older answers exist that are not in `items` yet."""
        return len(self._find()) > self._limit

    @Slot()
    def show_more(self) -> None:
        self._limit += PAGE
        self.refresh()

    @Slot(str, str, bool)
    def filter(self, words: str, source: str, saved: bool) -> None:
        if (words, source, saved) == (self._words, self._source, self._saved):
            return
        self._words, self._source, self._saved, self._limit = words, source, saved, PAGE
        self.refresh()

    def _refused(self, error: Exception) -> None:
        _log.warning("The history could not be changed: %s", error)
        self.failed.emit("Dash could not change its history file")
        self.refresh()

    def _change(self, work: Callable[[], Any], then: Callable[[Any], None] = lambda _value: None) -> None:
        """Do something to the file on another thread, because it may be busy for a while."""
        def ended(value: Any) -> None:
            then(value)
            self.refresh()

        self.run(work, ended, self._refused)

    @Slot(int, bool)
    def save(self, ident: int, saved: bool) -> None:
        self._change(lambda: self._history.set_saved(ident, saved))

    @Slot(int)
    def remove(self, ident: int) -> None:
        """Gone from the history, the answer window, and what later questions carry along."""
        def ended(entry: Any) -> None:
            if entry:
                self._gone[ident] = entry
                self._memory.forget(entry.answer)
                self.removed.emit(ident, entry.answer)

        self._change(lambda: self._history.remove(ident), ended)

    @Slot(int)
    def undo(self, ident: int) -> None:
        """Put an answer that was just deleted back."""
        entry = self._gone.pop(ident, None)
        if entry:
            self._restored = ident
            self._owed.append(entry)
            self.run(self.pay, self._paid)

    def _paid(self, done: bool) -> None:
        self.refresh()
        if not done:
            self.failed.emit("The history file is busy. Your answer comes back when it is free.")
            self._later.start()

    def _pay_later(self) -> None:
        self.run(self.pay, lambda done: self.refresh() if done else self._later.start())

    def pay(self) -> bool:
        """Put back what is owed. False while the file is still busy."""
        with self._paying:
            try:
                while self._owed:
                    self._history.restore(self._owed[0])
                    self._owed.pop(0)
            except (sqlite3.Error, OSError) as error:
                _log.warning("An answer could not be put back yet: %s", error)
                return False
        return True

    @Slot(float, float, result="QVariant")
    def during(self, began: float, lasted: float) -> List[dict]:
        """What Dash answered while a meeting went on, oldest first."""
        try:
            entries = self._history.between(began, began + lasted + 90)
        except sqlite3.Error as error:
            _log.warning("The history could not be read: %s", error)
            return []
        return [{"id": e.id, "question": e.question, "answer": e.answer, "time": time.strftime("%H:%M", time.localtime(e.asked))} for e in entries]

    @Slot(result=bool)
    def clear(self) -> bool:
        """Everything, also in a damaged file that was set aside."""
        self._memory.clear()
        self._gone.clear()
        self._owed.clear()
        done = False
        try:
            self._history.clear()
            store.drop_damaged(paths.data_dir(), paths.database_file().stem)
            done = True
        except (sqlite3.Error, OSError) as error:
            self._refused(error)
        self.refresh()
        self.cleared.emit()
        return done

    @Slot(QUrl, result=int)
    def export(self, url: QUrl) -> int:
        """How many answers were written, -1 when the table could not be saved, -2 when the history is busy."""
        try:
            return self._history.export(Path(url.toLocalFile()))
        except OSError:
            return -1
        except sqlite3.Error as error:
            _log.warning("The history could not be read: %s", error)
            return -2
