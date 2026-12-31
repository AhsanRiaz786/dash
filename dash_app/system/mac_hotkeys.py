"""Global shortcuts on macOS with an event tap. Needs the Accessibility permission.

Every key that is not one of Dash's shortcuts passes straight through and is
neither stored nor logged.
"""

from __future__ import annotations

import threading
import time
from typing import Callable, Dict, List, Tuple

from dash_app.core import log
from dash_app.system.chords import MAC_CODES, Chord

_log = log.get("hotkeys")
_COMMAND_KEYS = (54, 55)


class MacHotkeys:
    def __init__(self, on_press: Callable[[str], None], on_double_tap: Callable[[], None]) -> None:
        self._on_press, self._on_double_tap = on_press, on_double_tap
        self._chords: Dict[Tuple[int, int], str] = {}
        self._double_tap = 0.0
        self._last_command = 0.0
        self._stop = threading.Event()
        self._working = threading.Event()
        self._tap = None
        threading.Thread(target=self._run, name="hotkeys", daemon=True).start()

    def set(self, chords: Dict[str, Chord], double_tap: float) -> List[str]:
        import Quartz
        from ApplicationServices import AXIsProcessTrusted

        flags = {"Cmd": Quartz.kCGEventFlagMaskCommand, "Shift": Quartz.kCGEventFlagMaskShift,
                 "Alt": Quartz.kCGEventFlagMaskAlternate, "Ctrl": Quartz.kCGEventFlagMaskControl}
        self._chords = {
            (MAC_CODES[chord.key], sum(flags[m] for m in chord.modifiers)): name
            for name, chord in chords.items()}
        self._double_tap = double_tap
        # Right after the permission is given, the tap needs a moment to start.
        self._working.wait(2.5 if AXIsProcessTrusted() else 0)
        return [] if self._working.is_set() else list(chords)

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        import Quartz
        from ApplicationServices import AXIsProcessTrusted

        mask = (Quartz.CGEventMaskBit(Quartz.kCGEventKeyDown)
                | Quartz.CGEventMaskBit(Quartz.kCGEventFlagsChanged))
        while not self._stop.is_set():
            # Trying without the permission can bring up the system's question, again and again. Looking does not.
            if AXIsProcessTrusted():
                self._tap = Quartz.CGEventTapCreate(
                    Quartz.kCGSessionEventTap, Quartz.kCGHeadInsertEventTap,
                    Quartz.kCGEventTapOptionDefault, mask, self._received, None)
            if self._tap is not None:
                break
            # Not yet. It can be given while Dash runs, so look again.
            self._stop.wait(1.0)
        if self._tap is None:
            return
        source = Quartz.CFMachPortCreateRunLoopSource(None, self._tap, 0)
        loop = Quartz.CFRunLoopGetCurrent()
        Quartz.CFRunLoopAddSource(loop, source, Quartz.kCFRunLoopDefaultMode)
        Quartz.CGEventTapEnable(self._tap, True)
        self._working.set()
        while not self._stop.is_set():
            Quartz.CFRunLoopRunInMode(Quartz.kCFRunLoopDefaultMode, 0.25, False)
        Quartz.CGEventTapEnable(self._tap, False)

    def _received(self, _proxy, kind, event, _info):
        import Quartz

        try:
            if kind in (Quartz.kCGEventTapDisabledByTimeout,
                        Quartz.kCGEventTapDisabledByUserInput):
                Quartz.CGEventTapEnable(self._tap, True)  # the system pauses slow taps
                return event
            code = Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode)
            held = Quartz.CGEventGetFlags(event) & (
                Quartz.kCGEventFlagMaskCommand | Quartz.kCGEventFlagMaskShift
                | Quartz.kCGEventFlagMaskAlternate | Quartz.kCGEventFlagMaskControl)
            if kind == Quartz.kCGEventFlagsChanged:
                self._command_pressed(code, held == Quartz.kCGEventFlagMaskCommand)
                return event
            self._last_command = 0.0  # typing cancels a double tap
            name = self._chords.get((code, held))
            if name is None:
                return event
            if not Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventAutorepeat):
                self._on_press(name)
            return None  # keep the shortcut away from the app in front
        except Exception:
            _log.exception("Shortcut failed")
            return event

    def _command_pressed(self, code: int, alone: bool) -> None:
        if code not in _COMMAND_KEYS or not alone or not self._double_tap:
            return
        now = time.monotonic()
        if now - self._last_command < self._double_tap:
            self._last_command = 0.0
            self._on_double_tap()
        else:
            self._last_command = now
