"""Shared by every bridge: run slow work off the interface thread."""

from __future__ import annotations

import threading
from typing import Any, Callable, Optional

from PySide6.QtCore import QObject, Qt, Signal

from dash_app.core import log

_log = log.get("ui")


class Bridge(QObject):
    """`run` does `work` on another thread and calls back on this one."""

    _back = Signal(object, object)

    def __init__(self, parent: Optional[QObject] = None) -> None:
        super().__init__(parent)
        self._back.connect(lambda call, value: call(value), Qt.ConnectionType.QueuedConnection)

    def run(self, work: Callable[[], Any], then: Callable[[Any], None] = lambda _value: None,
            failed: Optional[Callable[[Exception], None]] = None) -> None:
        def task() -> None:
            try:
                value = work()
            except Exception as error:
                if failed is None:
                    _log.exception("Background work failed")
                else:
                    self.later(failed, error)
            else:
                self.later(then, value)

        threading.Thread(target=task, daemon=True).start()

    def later(self, call: Callable[[Any], None], value: Any = None) -> None:
        """Call something on the interface thread, from any thread."""
        try:
            self._back.emit(call, value)
        except RuntimeError:
            _log.info("Dash closed before background work could report back")


def problem(error: Exception) -> dict:
    """What a screen needs to explain a failure."""
    return {"title": getattr(error, "message", "") or "Something went wrong.",
            "fix": getattr(error, "fix", ""), "kind": getattr(error, "kind", "fault"),
            "who": getattr(error, "provider", "")}
