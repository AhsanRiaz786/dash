"""Shortcuts that work while another app is in front."""

from __future__ import annotations

import sys
from typing import Callable, Dict, List, Optional

from dash_app.system.chords import Chord, parse


class Hotkeys:
    """`set` takes {name: "Ctrl+Alt+G"} and returns the names it could not claim."""

    def __init__(self, on_press: Callable[[str], None],
                 on_double_tap: Callable[[], None],
                 on_change: Optional[Callable[[], None]] = None) -> None:
        if sys.platform == "win32":
            from dash_app.system.win_hotkeys import WindowsHotkeys as Backend
        elif sys.platform == "darwin":
            from dash_app.system.mac_hotkeys import MacHotkeys as Backend
        elif sys.platform.startswith("linux"):
            from dash_app.system.linux_hotkeys import LinuxHotkeys as Backend
        else:
            Backend = _Nothing
        self._backend = Backend(on_press, on_double_tap)
        if on_change is not None and hasattr(self._backend, "tell"):
            self._backend.tell(on_change)

    @property
    def unavailable(self) -> bool:
        return bool(getattr(self._backend, "unavailable", False))

    @property
    def managed(self) -> bool:
        return bool(getattr(self._backend, "managed", False))

    def configure(self) -> bool:
        action = getattr(self._backend, "configure", None)
        return bool(action()) if callable(action) else False

    def set(self, wanted: Dict[str, str], double_tap_seconds: float = 0.0) -> List[str]:
        chords: Dict[str, Chord] = {}
        failed = []
        for name, text in wanted.items():
            chord = parse(text) if text else None
            if chord is None or chord in chords.values():
                if text:
                    failed.append(name)
                continue
            chords[name] = chord
        return failed + self._backend.set(chords, double_tap_seconds)

    def stop(self) -> None:
        self._backend.stop()


class _Nothing:
    unavailable = True
    managed = False

    def __init__(self, *_callbacks) -> None:
        pass

    def set(self, chords: Dict[str, Chord], _double_tap: float) -> List[str]:
        return list(chords)

    def stop(self) -> None:
        pass
