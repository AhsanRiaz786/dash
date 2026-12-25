"""Speech files, documents and history, as the interface sees them."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from PySide6.QtCore import Property, QUrl, Signal, Slot

from dash_app.engine import catalog, documents, download
from dash_app.engine.history import History, Memory
from dash_app.engine.library import Library
from dash_app.engine.providers import NAMES
from dash_app.ui.bridge.base import Bridge, problem

PAGE = 200  # answers the history shows at once

class Models(Bridge):
    changed = Signal()
    finished = Signal()

    def __init__(self, settings) -> None:
        super().__init__()
        self._settings = settings
        self._cancel: Optional[threading.Event] = None
        self._done, self._total, self._problem = 0, 0, None
        self._shown = 0.0

    def _wanted(self) -> tuple:
        return catalog.needed(self._settings.get("audio.model"))

    @Property(bool, notify=changed)
    def ready(self) -> bool:
        return all(model.ready for model in self._wanted())

    @Property(bool, notify=changed)
    def busy(self) -> bool:
        return self._cancel is not None

    @Property(float, notify=changed)
    def progress(self) -> float:
        return self._done / self._total if self._total else 0.0

    @Property(str, notify=changed)
    def detail(self) -> str:
        total = self._total or sum(model.size for model in self._wanted() if not model.ready)
        return f"{self._done / 1e6:.0f} of {total / 1e6:.0f} MB" if self._cancel \
            else f"{total / 1e6:.0f} MB"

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

    @Slot()
    def start(self) -> None:
        if self._cancel is not None:
            return
        cancel = self._cancel = threading.Event()
        self._done, self._total, self._problem = 0, 0, None
        self.changed.emit()

        def progress(done: int, total: int) -> None:
            if time.monotonic() - self._shown > 0.1 or done == total:
                self._shown = time.monotonic()
                self.later(self._moved, (done, total))

        def failed(error: Exception) -> None:
            self._cancel = None
            self._problem = None if isinstance(error, download.Cancelled) else problem(error)
            self.changed.emit()

        self.run(lambda: download.download(self._wanted(), progress, cancel), self._ended, failed)

    def _moved(self, amounts: tuple) -> None:
        self._done, self._total = amounts
        self.changed.emit()

    def _ended(self, _value: Any) -> None:
        self._cancel = None
        self.changed.emit()
        self.finished.emit()

    @Slot()
    def cancel(self) -> None:
        if self._cancel is not None:
            self._cancel.set()


class Docs(Bridge):
    """Files wait in line, and also for the download that reading them needs."""

    changed = Signal()

    def __init__(self, library: Library, models: Models) -> None:
        super().__init__()
        self._library, self._models = library, models
        self._queue: List[Tuple[Path, str]] = []
        self._cancel = threading.Event()
        self._busy, self._progress, self._problem = "", 0.0, None
        models.finished.connect(self._next)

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

    @Property(float, notify=changed)
    def progress(self) -> float:
        return self._progress

    @Property("QVariant", notify=changed)
    def problem(self) -> Any:
        return self._problem

    @Slot("QVariantList", str)
    def add(self, urls: list, kind: str) -> None:
        refused = []
        for file in (Path(QUrl(url).toLocalFile()) for url in urls):
            try:
                documents.check(file)
                if (file, kind) not in self._queue:
                    self._queue.append((file, kind))
            except documents.DocumentError as error:
                refused.append((file.name, error))
        self._problem = _refused(refused)
        self.changed.emit()
        self._next()

    @Slot()
    def _next(self) -> None:
        if self._busy or not self._queue or not catalog.UNDERSTANDING.ready:
            return
        jobs, self._queue = self._queue, []

        def work(step: Callable[[float], None]) -> list:
            refused = []
            for number, (file, kind) in enumerate(jobs):
                try:
                    self._library.add(file, kind, lambda part, n=number: step((n + part) / len(jobs)))
                except Stopped:
                    raise
                except Exception as error:
                    refused.append((file.name, error))
            return refused

        self._work(jobs[0][0].name if len(jobs) == 1 else f"{len(jobs)} files", work)

    def _work(self, label: str, work: Callable) -> None:
        cancel = self._cancel = threading.Event()
        self._busy, self._progress = label, 0.0
        self.changed.emit()

        def step(part: float) -> None:
            if cancel.is_set():
                raise Stopped
            self.later(self._step, part)

        def ended(result: Any) -> None:
            self._busy = ""
            if isinstance(result, list) and result:
                self._problem = _refused(result)
            elif isinstance(result, Exception) and not isinstance(result, Stopped):
                self._problem = problem(result)
            self.changed.emit()
            self._next()

        self.run(lambda: work(step), ended, ended)

    def _step(self, part: float) -> None:
        self._progress = part
        self.changed.emit()

    @Slot()
    def cancel(self) -> None:
        """Stop reading. Files that are finished stay."""
        self._cancel.set()

    @Slot()
    def forget_waiting(self) -> None:
        self._queue = []
        self.changed.emit()

    @Slot(str)
    def remove(self, ident: str) -> None:
        self._library.remove(ident)
        self.changed.emit()

    @Slot()
    def clear(self) -> None:
        self._library.clear()
        self.changed.emit()

    @Slot()
    def reindex(self) -> None:
        if not self._busy:
            self._work("your documents", lambda step: self._library.reindex(step))

    @Slot()
    def dismiss(self) -> None:
        self._problem = None
        self.changed.emit()


class Stopped(Exception):
    """The person pressed Stop."""


def _refused(files: List[Tuple[str, Exception]]) -> Any:
    """Name each file that was left out, and why."""
    if not files:
        return None
    reasons = [getattr(error, "message", "Something went wrong with it.") for _name, error in files]
    if len(files) == 1:
        return {"title": f"{files[0][0]} was not added", "fix": reasons[0], "kind": "document"}
    return {"title": f"{len(files)} files were not added", "kind": "document",
            "fix": "\n".join(f"{name}: {why}" for (name, _e), why in zip(files[:4], reasons))}


class Past(Bridge):
    """History, newest first."""

    changed = Signal()

    def __init__(self, history: History, memory: Memory) -> None:
        super().__init__()
        self._history, self._memory = history, memory
        self._words, self._source, self._saved, self._limit = "", "", False, PAGE
        self._gone: Dict[int, Any] = {}  # deleted a moment ago, by number
        self._back = 0

    @Property(int, notify=changed)
    def back(self) -> int:
        """The answer that was put back a moment ago, until `settled`."""
        return self._back

    @Slot()
    def settled(self) -> None:
        self._back = 0

    @Property("QVariant", notify=changed)
    def items(self) -> List[dict]:
        today = time.strftime("%Y%j")
        out = []
        for e in self._history.find(self._words, self._source, self._saved, self._limit):
            when = time.localtime(e.asked)
            day = "Today" if time.strftime("%Y%j", when) == today else time.strftime("%d %B", when)
            out.append({"id": e.id, "question": e.question, "answer": e.answer, "source": e.source,
                        "provider": NAMES.get(e.provider, e.provider), "saved": e.saved, "day": day,
                        "time": time.strftime("%H:%M", when), "seconds": round(e.seconds, 1)})
        return out

    @Property(bool, notify=changed)
    def filtered(self) -> bool:
        return bool(self._words or self._source or self._saved)

    @Property(bool, notify=changed)
    def more(self) -> bool:
        """Older answers exist that are not in `items` yet."""
        return len(self._history.find(self._words, self._source, self._saved,
                                      self._limit + 1)) > self._limit

    @Slot()
    def show_more(self) -> None:
        self._limit += PAGE
        self.changed.emit()

    @Slot(str, str, bool)
    def filter(self, words: str, source: str, saved: bool) -> None:
        self._words, self._source, self._saved, self._limit = words, source, saved, PAGE
        self.changed.emit()

    @Slot()
    def refresh(self) -> None:
        self.changed.emit()

    @Slot(int, bool)
    def save(self, ident: int, saved: bool) -> None:
        self._history.set_saved(ident, saved)
        self.changed.emit()

    @Slot(int)
    def remove(self, ident: int) -> None:
        """Gone from the history, and from what later questions carry along."""
        entry = self._history.remove(ident)
        if entry:
            self._gone[ident] = entry
            self._memory.forget(entry.answer)
        self.changed.emit()

    @Slot(int)
    def undo(self, ident: int) -> None:
        """Put an answer that was just deleted back."""
        entry = self._gone.pop(ident, None)
        if entry:
            self._history.restore(entry)
            self._back = ident
            self.changed.emit()

    @Slot()
    def clear(self) -> None:
        self._history.clear()
        self._memory.clear()
        self._gone.clear()
        self.changed.emit()

    @Slot(QUrl, result=int)
    def export(self, url: QUrl) -> int:
        """How many answers were written, or -1 when the file could not be saved."""
        try:
            return self._history.export(Path(url.toLocalFile()))
        except OSError:
            return -1
