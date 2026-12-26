"""How a second start of Dash, or its installer, reaches the Dash that is running.

Only the same person can knock, and only under a name that changes with every start and stands in
Dash's own folder. A caller says one short word and is never waited for."""

from __future__ import annotations

import secrets
import time
from typing import Callable, List, Optional, Tuple

from PySide6.QtCore import QObject, QThread, QTimer
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from dash_app.core import log, paths

_log = log.get("door")
WORDS = (b"show", b"quit")
_LONGEST = 16      # bytes that are ever read of one caller
_PATIENCE = 2      # seconds until a silent caller has to go
_WAITING = 20      # silent callers at a time. One more, and the first of them has to go


def _note():
    return paths.data_dir() / "door"


def knock(word: bytes, patience: float = 9.0) -> bool:
    """Pass a word on to the running Dash. It may still be opening, so ask more than once."""
    until = time.monotonic() + patience
    while time.monotonic() < until:
        try:
            name = _note().read_text(encoding="ascii").strip()
        except (OSError, UnicodeDecodeError):
            name = ""
        if name:
            socket = QLocalSocket()
            socket.connectToServer(name)
            if socket.waitForConnected(300):
                socket.write(word)
                if socket.waitForBytesWritten(1500):  # false while the other one is busy opening
                    return True
        QThread.msleep(150)
    return False


class Door(QObject):
    """Open from the first moment, so that a second click finds this copy. It answers once `heard` is set."""

    def __init__(self) -> None:
        super().__init__()
        self._heard: Optional[Callable[[bytes], None]] = None
        self._early = b""
        self._silent: List[Tuple[float, QLocalSocket]] = []
        self._clock = QTimer(self, interval=500)
        self._clock.timeout.connect(self._tidy)
        self._server = QLocalServer(self)
        self._server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)  # nobody else may knock
        self._server.newConnection.connect(self._come_in)
        name = f"dash-{secrets.token_hex(16)}"
        self.open = self._server.listen(name)
        if not self.open:
            _log.warning("A second start cannot reach this one: %s", self._server.errorString())
            return
        try:
            _note().write_text(name, encoding="ascii")
        except OSError as error:
            _log.warning("A second start cannot reach this one: %s", type(error).__name__)

    def answer(self, heard: Callable[[bytes], None]) -> None:
        self._heard = heard
        if self._early:
            word, self._early = self._early, b""
            heard(word)

    def close(self) -> None:
        self._clock.stop()
        self._server.close()
        for _since, caller in list(self._silent):
            caller.abort()
        _note().unlink(missing_ok=True)

    def _come_in(self) -> None:
        while caller := self._server.nextPendingConnection():
            caller.setReadBufferSize(_LONGEST)
            caller.readyRead.connect(lambda one=caller: self._listen(one))
            caller.disconnected.connect(lambda one=caller: self._forget(one))
            caller.disconnected.connect(caller.deleteLater)
            self._silent.append((time.monotonic(), caller))
            self._listen(caller)
            if len(self._silent) > _WAITING:
                self._silent[0][1].abort()
        if self._silent and not self._clock.isActive():
            self._clock.start()

    def _forget(self, caller: QLocalSocket) -> None:
        self._silent = [one for one in self._silent if one[1] is not caller]

    def _tidy(self) -> None:
        """One clock for all of them, however many there are."""
        late = time.monotonic() - _PATIENCE
        for caller in [one for since, one in self._silent if since < late]:
            caller.abort()
        if not self._silent:
            self._clock.stop()

    def _listen(self, caller: QLocalSocket) -> None:
        word = bytes(caller.readAll().data())[:_LONGEST]
        if not word:
            return
        caller.readyRead.disconnect()
        caller.abort()
        if word not in WORDS:
            return
        if self._heard:
            self._heard(word)
        else:
            self._early = word
