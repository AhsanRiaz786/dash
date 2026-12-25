"""What Dash needs from Windows. `mac.py` offers the same functions."""

from __future__ import annotations

import ctypes
import sys
import time
from typing import Dict, Optional

KEY_STORE = "Windows Credential Manager"
TRAY_PLACE = "next to the clock"
MICROPHONE_FIX = "Open Windows Settings, Privacy, Microphone and allow desktop apps."

_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
_APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
_ENTRY = "Dash"


def prepare_app() -> None:
    """Give Dash its own taskbar button, and a name the installer looks for before it
    replaces files."""
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Dash.Desktop")
    ctypes.windll.kernel32.CreateMutexW(None, False, "DashDesktopRunning")


def reduce_motion() -> bool:
    """The person asked the system for less animation."""
    on = ctypes.c_int(1)
    ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
    return not on.value


def clipboard_number() -> int:
    """Changes every time anything is copied."""
    return ctypes.windll.user32.GetClipboardSequenceNumber()


def press_copy() -> None:
    """Press Ctrl+C in the app in front."""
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


def tint_title_bar(window_id: int, background: str, text: str) -> None:
    """Windows 11 paints the title bar in the window's own colour."""
    def number(colour: str) -> ctypes.c_int:
        red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
        return ctypes.c_int(blue << 16 | green << 8 | red)

    dark = ctypes.c_int(int(background[1:3], 16) < 0x80)
    for attribute, value in ((20, dark), (35, number(background)), (34, number(background)),
                             (36, number(text))):
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(window_id), attribute, ctypes.byref(value), 4)


def permissions() -> Dict[str, bool]:
    """Windows asks for nothing up front. A blocked microphone shows up when it is opened."""
    return {}


def ask_permission(_name: str) -> None:
    pass


def prepare_overlay(_window_id: int, _in_capture: bool) -> None:
    """The window flags already keep the overlay on top. It shows in captures."""


# -- start at sign-in ----------------------------------------------------------------


def _command() -> str:
    """What to run, or "" when Dash runs from its source code."""
    return f'"{sys.executable}" --hidden' if getattr(sys, "frozen", False) else ""


def starts_at_sign_in() -> Optional[bool]:
    """None when this copy of Dash can't be started by the system."""
    import winreg

    if not _command():
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN) as key:
            winreg.QueryValueEx(key, _ENTRY)
    except OSError:
        return False
    try:
        # Task Manager keeps its own switch: an odd first byte means turned off there.
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _APPROVED) as key:
            return not winreg.QueryValueEx(key, _ENTRY)[0][0] & 1
    except OSError:
        return True


def start_at_sign_in(wanted: bool) -> None:
    import winreg

    if wanted:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, _RUN) as key:
            winreg.SetValueEx(key, _ENTRY, 0, winreg.REG_SZ, _command())
    for place in (_APPROVED,) if wanted else (_APPROVED, _RUN):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, place, 0, winreg.KEY_SET_VALUE) as key:
                winreg.DeleteValue(key, _ENTRY)
        except OSError:
            pass  # it was not there
