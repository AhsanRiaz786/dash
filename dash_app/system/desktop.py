"""Small questions for the operating system: motion, theme, permissions, windows."""

from __future__ import annotations

import ctypes
import subprocess
import sys
from typing import Dict

from dash_app.core import log

_log = log.get("desktop")
MAC, WINDOWS = sys.platform == "darwin", sys.platform == "win32"


def reduce_motion() -> bool:
    """The person asked the system for less animation."""
    try:
        if WINDOWS:
            on = ctypes.c_int(1)
            ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
            return not on.value
        if MAC:
            from AppKit import NSWorkspace
            return bool(NSWorkspace.sharedWorkspace().accessibilityDisplayShouldReduceMotion())
    except Exception:
        _log.warning("Could not read the motion setting")
    return False


def clipboard_number() -> int:
    """Changes every time anything is copied."""
    if WINDOWS:
        return ctypes.windll.user32.GetClipboardSequenceNumber()
    if MAC:
        from AppKit import NSPasteboard
        return int(NSPasteboard.generalPasteboard().changeCount())
    return 0


def tint_title_bar(window_id: int, background: str, text: str) -> None:
    """Windows 11 paints the title bar in the window's own colour."""
    if not WINDOWS:
        return

    def number(colour: str) -> ctypes.c_int:
        red, green, blue = (int(colour[i:i + 2], 16) for i in (1, 3, 5))
        return ctypes.c_int(blue << 16 | green << 8 | red)

    dark = ctypes.c_int(int(background[1:3], 16) < 0x80)
    for attribute, value in ((20, dark), (35, number(background)), (34, number(background)),
                             (36, number(text))):
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(window_id), attribute, ctypes.byref(value), 4)


def permissions() -> Dict[str, bool]:
    """macOS only: which permissions Dash has. Empty elsewhere."""
    if not MAC:
        return {}
    try:
        import Quartz
        from ApplicationServices import AXIsProcessTrusted
        return {"screen": bool(Quartz.CGPreflightScreenCaptureAccess()),
                "accessibility": bool(AXIsProcessTrusted())}
    except Exception:
        _log.warning("Could not read the permissions")
        return {"screen": False, "accessibility": False}


def ask_permission(name: str) -> None:
    """macOS only: show the system's own question, then the right settings page."""
    if not MAC:
        return
    if name == "screen":
        import Quartz
        Quartz.CGRequestScreenCaptureAccess()
    page = {"screen": "Privacy_ScreenCapture", "accessibility": "Privacy_Accessibility",
            "microphone": "Privacy_Microphone"}[name]
    subprocess.run(["open", f"x-apple.systempreferences:com.apple.preference.security?{page}"],
                   check=False)


def prepare_overlay(view_id: int, in_capture: bool) -> None:
    """macOS only: keep the overlay above full-screen apps and set capture visibility."""
    if not MAC:
        return
    import objc
    from AppKit import (NSStatusWindowLevel, NSWindowCollectionBehaviorCanJoinAllSpaces,
                        NSWindowCollectionBehaviorFullScreenAuxiliary, NSWindowSharingNone,
                        NSWindowSharingReadOnly)

    window = objc.objc_object(c_void_p=view_id).window()
    window.setLevel_(NSStatusWindowLevel)
    window.setCollectionBehavior_(NSWindowCollectionBehaviorCanJoinAllSpaces
                                  | NSWindowCollectionBehaviorFullScreenAuxiliary)
    window.setHidesOnDeactivate_(False)
    window.setSharingType_(NSWindowSharingReadOnly if in_capture else NSWindowSharingNone)
