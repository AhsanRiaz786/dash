"""Global shortcuts on Windows with RegisterHotKey.

The system delivers only the shortcuts Dash asked for. There is no keyboard
hook, so Dash never sees anything else that is typed.
"""

from __future__ import annotations

import ctypes
import queue
import threading
from ctypes import wintypes
from typing import Callable, Dict, List

from dash_app.system.chords import WINDOWS_CODES, Chord

_WM_HOTKEY, _WM_APP = 0x0312, 0x8000
_NO_REPEAT = 0x4000
_FLAGS = {"Alt": 1, "Ctrl": 2, "Shift": 4, "Cmd": 8}


class WindowsHotkeys:
    """RegisterHotKey belongs to a thread, so one thread owns all of them."""

    def __init__(self, on_press: Callable[[str], None], _on_double_tap: Callable[[], None]) -> None:
        self._on_press = on_press
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._jobs: "queue.Queue" = queue.Queue()
        self._names: Dict[int, str] = {}
        started = threading.Event()
        self._thread = threading.Thread(target=self._run, args=(started,), name="hotkeys",
                                        daemon=True)
        self._thread.start()
        started.wait(2)

    def _run(self, started: threading.Event) -> None:
        self._thread_id = ctypes.WinDLL("kernel32").GetCurrentThreadId()
        message = wintypes.MSG()
        self._user32.PeekMessageW(ctypes.byref(message), None, 0, 0, 0)  # creates the queue
        started.set()
        while self._user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == _WM_HOTKEY:
                name = self._names.get(message.wParam)
                if name:
                    self._on_press(name)
            elif message.message == _WM_APP:
                chords, reply = self._jobs.get()
                reply.put(self._register(chords))
                if chords is None:
                    return

    def _register(self, chords: "Dict[str, Chord] | None") -> List[str]:
        for ident in self._names:
            self._user32.UnregisterHotKey(None, ident)
        self._names = {}
        failed = []
        for ident, (name, chord) in enumerate((chords or {}).items(), start=1):
            flags = sum(_FLAGS[modifier] for modifier in chord.modifiers) | _NO_REPEAT
            if self._user32.RegisterHotKey(None, ident, flags, WINDOWS_CODES[chord.key]):
                self._names[ident] = name
            else:
                failed.append(name)  # another app already uses it
        return failed

    def _send(self, chords: "Dict[str, Chord] | None") -> List[str]:
        reply: "queue.Queue[List[str]]" = queue.Queue()
        self._jobs.put((chords, reply))
        self._user32.PostThreadMessageW(self._thread_id, _WM_APP, 0, 0)
        try:
            return reply.get(timeout=2)
        except queue.Empty:
            return list(chords or {})

    def set(self, chords: Dict[str, Chord], _double_tap: float) -> List[str]:
        return self._send(chords)

    def stop(self) -> None:
        self._send(None)
