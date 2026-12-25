"""Speech files, documents and history, as the interface sees them."""

from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Any, List, Optional

from PySide6.QtCore import Property, QUrl, Signal, Slot

from dash_app.engine import catalog, download
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.providers import NAMES
from dash_app.ui.bridge.base import Bridge, problem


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
    changed = Signal()

    def __init__(self, library: Library, models: Models) -> None:
        super().__init__()
        self._library, self._models = library, models
        self._busy, self._progress, self._problem = "", 0.0, None

    @Property("QVariant", notify=changed)
    def items(self) -> List[dict]:
        return [{"id": d.id, "name": d.name, "kind": d.kind, "passages": d.passages,
                 "added": time.strftime("%d %b %Y", time.localtime(d.added))}
                for d in self._library.list()]

    @Property(str, notify=changed)
    def busy(self) -> str:
        return self._busy

    @Property(float, notify=changed)
    def progress(self) -> float:
        return self._progress

    @Property("QVariant", notify=changed)
    def problem(self) -> Any:
        return self._problem

    def _step(self, part: float) -> None:
        self._progress = part
        self.changed.emit()

    def _work(self, label: str, work) -> None:
        self._busy, self._progress, self._problem = label, 0.0, None
        self.changed.emit()

        def ended(error: Any = None) -> None:
            self._busy = ""
            self._problem = problem(error) if isinstance(error, Exception) else None
            self.changed.emit()

        self.run(work, ended, ended)

    @Slot("QVariantList", str)
    def add(self, urls: list, kind: str) -> None:
        files = [Path(QUrl(url).toLocalFile()) for url in urls]
        if not files or self._busy:
            return
        if not catalog.UNDERSTANDING.ready:
            self._problem = {"title": "Dash is still downloading what it needs to read documents.",
                             "fix": "Add the file again when the download ends.", "kind": "wait"}
            self.changed.emit()
            return

        def work() -> None:
            for number, file in enumerate(files):
                self._library.add(file, kind, lambda part, n=number:
                                  self.later(self._step, (n + part) / len(files)))

        self._work(files[0].name if len(files) == 1 else f"{len(files)} files", work)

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
        self._work("your documents", lambda: self._library.reindex(
            lambda part: self.later(self._step, part)) and None)

    @Slot()
    def dismiss(self) -> None:
        self._problem = None
        self.changed.emit()


class Past(Bridge):
    """History, newest first."""

    changed = Signal()

    def __init__(self, history: History) -> None:
        super().__init__()
        self._history = history
        self._words, self._source, self._saved = "", "", False

    @Property("QVariant", notify=changed)
    def items(self) -> List[dict]:
        today = time.strftime("%Y%j")
        out = []
        for e in self._history.find(self._words, self._source, self._saved):
            when = time.localtime(e.asked)
            day = "Today" if time.strftime("%Y%j", when) == today else time.strftime("%d %B", when)
            out.append({"id": e.id, "question": e.question, "answer": e.answer, "source": e.source,
                        "provider": NAMES.get(e.provider, e.provider), "saved": e.saved, "day": day,
                        "time": time.strftime("%H:%M", when), "seconds": round(e.seconds, 1)})
        return out

    @Property(bool, notify=changed)
    def filtered(self) -> bool:
        return bool(self._words or self._source or self._saved)

    @Slot(str, str, bool)
    def filter(self, words: str, source: str, saved: bool) -> None:
        self._words, self._source, self._saved = words, source, saved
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
        self._history.remove(ident)
        self.changed.emit()

    @Slot()
    def clear(self) -> None:
        self._history.clear()
        self.changed.emit()

    @Slot(QUrl, result=int)
    def export(self, url: QUrl) -> int:
        """How many answers were written, or -1 when the file could not be saved."""
        try:
            return self._history.export(Path(url.toLocalFile()))
        except OSError:
            return -1
