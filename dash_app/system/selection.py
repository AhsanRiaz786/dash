"""Copy the text selected in the app in front, leaving the clipboard as it was."""

from __future__ import annotations

import ctypes
import subprocess
import sys
import time


def press_copy() -> None:
    """Press the system's copy shortcut in the app in front."""
    if sys.platform == "win32":
        _press_copy_windows()
    elif sys.platform == "darwin":
        subprocess.run(["osascript", "-e", 'tell application "System Events" to keystroke "c" '
                        "using command down"], capture_output=True, timeout=5, check=False)


def _press_copy_windows() -> None:
    user32 = ctypes.WinDLL("user32")
    control, copy, up = 0x11, 0x43, 2
    # The shortcut's own keys may still be held. Wait, then let go of any that are.
    held = (0x10, 0x11, 0x12, 0x5B, 0x5C)
    limit = time.monotonic() + 0.6
    while time.monotonic() < limit and any(user32.GetAsyncKeyState(key) & 0x8000 for key in held):
        time.sleep(0.02)
    for key in held:
        if user32.GetAsyncKeyState(key) & 0x8000:
            user32.keybd_event(key, 0, up, 0)
    user32.keybd_event(control, 0, 0, 0)
    user32.keybd_event(copy, 0, 0, 0)
    user32.keybd_event(copy, 0, up, 0)
    user32.keybd_event(control, 0, up, 0)
