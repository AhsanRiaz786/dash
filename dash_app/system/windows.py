"""What Dash needs from Windows. `mac.py` offers the same functions."""

from __future__ import annotations

import ctypes
import sys
import time
from typing import Dict, List, Optional, Tuple

KEY_STORE = "the password store of Windows"
TRAY_PLACE = "next to the clock"
MICROPHONE_FIX = "Open Windows Settings, Privacy, Microphone and allow desktop apps."

_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
_APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
_ENTRY = "Dash"
_MICROPHONE = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"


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
    _press(0x43)


def press_paste() -> None:
    """Press Ctrl+V in the app in front."""
    _press(0x56)


def _press(letter: int) -> None:
    user32 = ctypes.WinDLL("user32")
    control, up = 0x11, 2
    # The shortcut's own keys may still be held. Wait, then let go of any that are.
    held = (0x10, 0x11, 0x12, 0x5B, 0x5C)
    limit = time.monotonic() + 0.6
    while time.monotonic() < limit and any(user32.GetAsyncKeyState(key) & 0x8000 for key in held):
        time.sleep(0.02)
    for key in held:
        if user32.GetAsyncKeyState(key) & 0x8000:
            user32.keybd_event(key, 0, up, 0)
    user32.keybd_event(control, 0, 0, 0)
    user32.keybd_event(letter, 0, 0, 0)
    user32.keybd_event(letter, 0, up, 0)
    user32.keybd_event(control, 0, up, 0)


def play(file: str) -> None:
    """A short sound, without waiting for its end."""
    import winsound
    winsound.PlaySound(file, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)


def default_sound(kind: str) -> str:
    """The id of the speaker ("output") or microphone ("input") in use, asked afresh.

    "" when nothing is connected. The sound libraries only read the devices once, so they
    keep naming the one that was in use when Dash opened.
    """
    def guid(text: str):
        value = (ctypes.c_byte * 16)()
        ctypes.oledll.ole32.CLSIDFromString(text, value)
        return value

    def method(this: ctypes.c_void_p, index: int, *types):
        table = ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        return ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *types)(table[index])

    release = 2  # the place of Release in every COM object
    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx(None, 0)
    devices, device, name = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
    ctypes.oledll.ole32.CoCreateInstance(
        guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}"), None, 23,
        guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}"), ctypes.byref(devices))
    try:
        method(devices, 4, ctypes.c_int, ctypes.c_int, ctypes.c_void_p)(
            devices, 1 if kind == "input" else 0, 0, ctypes.byref(device))
        method(device, 5, ctypes.c_void_p)(device, ctypes.byref(name))
        return ctypes.wstring_at(name)
    except OSError:
        return ""
    finally:
        ole32.CoTaskMemFree(name)
        for thing in (device, devices):
            if thing:
                method(thing, release)(thing)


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


def microphone_users() -> Optional[List[str]]:
    """The programs that have the microphone open now. Windows keeps this list for its own microphone sign."""
    import winreg

    # An entry that a crash left open is older than this start of Windows.
    ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_uint64
    started = time.time() - ctypes.windll.kernel32.GetTickCount64() / 1000 - 60
    found: List[str] = []

    def look(path: str) -> None:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as folder:
            for index in range(winreg.QueryInfoKey(folder)[0]):
                name = winreg.EnumKey(folder, index)
                if name == "NonPackaged":
                    look(f"{path}\\{name}")
                    continue
                try:
                    with winreg.OpenKey(folder, name) as entry:
                        begun, ended = (winreg.QueryValueEx(entry, one)[0] for one in ("LastUsedTimeStart", "LastUsedTimeStop"))
                except OSError:
                    continue
                if ended == 0 and begun / 10_000_000 - 11_644_473_600 >= started:
                    found.append(name)

    try:
        look(_MICROPHONE)
    except FileNotFoundError:
        return []  # nothing has used a microphone on this computer yet
    return found


def window_titles(programs: Tuple[str, ...]) -> List[str]:
    """What the open windows of a program are called. `programs` is how the name of its file may begin."""
    user, kernel, found = ctypes.windll.user32, ctypes.windll.kernel32, []
    kernel.OpenProcess.restype = ctypes.c_void_p
    each = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def one(window: int, _more: int) -> bool:
        length = user.GetWindowTextLengthW(ctypes.c_void_p(window))
        if not length or not user.IsWindowVisible(ctypes.c_void_p(window)):
            return True
        ident, size = ctypes.c_ulong(), ctypes.c_ulong(1024)
        user.GetWindowThreadProcessId(ctypes.c_void_p(window), ctypes.byref(ident))
        process = kernel.OpenProcess(0x1000, False, ident)      # only its name may be asked
        if not process:
            return True
        path = ctypes.create_unicode_buffer(1024)
        known = kernel.QueryFullProcessImageNameW(ctypes.c_void_p(process), 0, path, ctypes.byref(size))
        kernel.CloseHandle(ctypes.c_void_p(process))
        if known and path.value.rsplit("\\", 1)[-1].lower().startswith(programs):
            title = ctypes.create_unicode_buffer(length + 1)
            user.GetWindowTextW(ctypes.c_void_p(window), title, length + 1)
            found.append(title.value)
        return True

    user.EnumWindows(each(one), None)
    return found


def see_through() -> bool:
    return True


def permissions() -> Dict[str, bool]:
    """Windows asks for nothing up front. A blocked microphone shows up when it is opened."""
    return {}


def ask_permission(_name: str) -> None:
    pass


def prepare_overlay(window_id: int, in_capture: bool) -> bool:
    """Set whether screen sharing shows the overlay. The window flags already keep it on top.
    False when Windows refused to leave it out."""
    change = ctypes.WinDLL("user32").SetWindowDisplayAffinity
    change.argtypes = (ctypes.c_void_p, ctypes.c_uint32)
    if in_capture:
        change(window_id, 0)
        return True
    # Left out completely since Windows 10 version 2004. Before that a black area stands in its place.
    return bool(change(window_id, 0x11) or change(window_id, 0x1))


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
