"""What Dash needs from Linux. `windows.py` and `mac.py` offer the same functions."""

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from dash_app.system import linux_portal

KEY_STORE = "your system keyring"
TRAY_PLACE = "in the system tray"
MICROPHONE_FIX = (
    "Open your system Sound settings and check that your Microphone is connected and not muted."
)

_clipboard_count = 0
_clipboard_hooked = False


def _bump_clipboard(mode) -> None:
    global _clipboard_count
    from PySide6.QtGui import QClipboard

    if mode == QClipboard.Mode.Clipboard:
        _clipboard_count += 1


def _ensure_clipboard_hook() -> None:
    global _clipboard_hooked
    if _clipboard_hooked or "PySide6.QtGui" not in sys.modules:
        return
    from PySide6.QtGui import QGuiApplication

    if QGuiApplication.instance() is None:
        return
    QGuiApplication.clipboard().changed.connect(_bump_clipboard)
    _clipboard_hooked = True


def _config_dir() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    return Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / ".config"


def _autostart_file() -> Path:
    return _config_dir() / "autostart" / f"{linux_portal.APP_ID}.desktop"


def _escape_exec_arg(arg: str) -> str:
    """Quote an argument according to the freedesktop Desktop Entry Exec spec."""
    escaped = (
        arg.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("`", "\\`")
        .replace("$", "\\$")
        .replace("%", "%%")
    )
    return f'"{escaped}"'


def _exec_target() -> str:
    return os.environ.get("APPIMAGE", "").strip() or sys.executable


def prepare_app() -> None:
    """Set the reverse-DNS desktop ID so Wayland, X11 and portals match the .desktop file."""
    from PySide6.QtGui import QGuiApplication

    QGuiApplication.setDesktopFileName(linux_portal.APP_ID)


def reduce_motion() -> bool:
    """The person asked the system for less animation."""
    return linux_portal.read_reduced_motion()


def clipboard_number() -> int:
    """Changes every time anything is copied to the main clipboard."""
    _ensure_clipboard_hook()
    return _clipboard_count


def _key_held(x11, dpy, keymap, keysym: int) -> bool:
    code = x11.XKeysymToKeycode(dpy, keysym)
    if not code:
        return False
    return bool(keymap[code >> 3] & (1 << (code & 7)))


def _press_ctrl(letter: str) -> None:
    """Press Ctrl+<letter> in the X11 app in front. Wayland blocks synthetic keystrokes."""
    if linux_portal.is_wayland() or not os.environ.get("DISPLAY"):
        return
    x11 = ctypes.CDLL("libX11.so.6")
    xtst = ctypes.CDLL("libXtst.so.6")
    x11.XOpenDisplay.argtypes = (ctypes.c_char_p,)
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XCloseDisplay.argtypes = (ctypes.c_void_p,)
    x11.XKeysymToKeycode.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
    x11.XKeysymToKeycode.restype = ctypes.c_ubyte
    x11.XQueryKeymap.argtypes = (ctypes.c_void_p, ctypes.c_char * 32)
    x11.XSync.argtypes = (ctypes.c_void_p, ctypes.c_int)
    x11.XFlush.argtypes = (ctypes.c_void_p,)
    xtst.XTestFakeKeyEvent.argtypes = (ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong)

    dpy = x11.XOpenDisplay(None)
    if not dpy:
        return
    try:
        # Modifiers: Shift_L/R, Control_L/R, Alt_L/R, Super_L/R
        held = (0xFFE1, 0xFFE2, 0xFFE3, 0xFFE4, 0xFFE9, 0xFFEA, 0xFFEB, 0xFFEC)
        keymap = (ctypes.c_char * 32)()
        limit = time.monotonic() + 0.6
        while time.monotonic() < limit:
            x11.XQueryKeymap(dpy, keymap)
            raw = bytes(keymap)
            if not any(_key_held(x11, dpy, raw, sym) for sym in held):
                break
            time.sleep(0.02)
        x11.XQueryKeymap(dpy, keymap)
        raw = bytes(keymap)
        for sym in held:
            if _key_held(x11, dpy, raw, sym):
                xtst.XTestFakeKeyEvent(dpy, x11.XKeysymToKeycode(dpy, sym), 0, 0)
        ctrl = x11.XKeysymToKeycode(dpy, 0xFFE3)
        key = x11.XKeysymToKeycode(dpy, ord(letter))
        if ctrl and key:
            xtst.XTestFakeKeyEvent(dpy, ctrl, 1, 0)
            xtst.XTestFakeKeyEvent(dpy, key, 1, 0)
            xtst.XTestFakeKeyEvent(dpy, key, 0, 0)
            xtst.XTestFakeKeyEvent(dpy, ctrl, 0, 0)
        x11.XSync(dpy, 0)
        x11.XFlush(dpy)
    finally:
        x11.XCloseDisplay(dpy)


def press_copy() -> None:
    """Press Ctrl+C in the X11 app in front. Wayland blocks synthetic keystrokes."""
    _press_ctrl("c")


def press_paste() -> None:
    """Press Ctrl+V in the X11 app in front. Wayland blocks synthetic keystrokes."""
    _press_ctrl("v")


def play(file: str) -> None:
    """A short sound, without waiting for its end."""
    if not file or not os.path.isfile(file):
        return
    player = shutil.which("paplay") or shutil.which("pw-play")
    if not player:
        return
    subprocess.Popen(
        [player, file],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def default_sound(kind: str) -> str:
    """The id of the speaker ("output") or microphone ("input") in use, asked afresh."""
    from dash_app.system import linux_sound

    return linux_sound.default_device(kind)


def tint_title_bar(window_id: int, background: str, text: str) -> None:
    """The desktop theme draws Linux window title bars."""


def microphone_users() -> Optional[List[str]]:
    """The programs that have a microphone stream open in PulseAudio or PipeWire."""
    from dash_app.system import linux_sound

    return linux_sound.recording_clients()


def _proc_names(pid: int) -> Tuple[str, ...]:
    names: List[str] = []
    for entry in ("comm", "exe"):
        try:
            if entry == "comm":
                text = Path(f"/proc/{pid}/comm").read_text(encoding="utf-8", errors="ignore").strip()
            else:
                text = os.path.basename(os.readlink(f"/proc/{pid}/exe"))
            if text:
                names.append(text.lower())
        except OSError:
            continue
    return tuple(names)


def _x11_property(x11, dpy, window: int, atom: int, req_type: int = 0) -> Tuple[int, int, bytes]:
    actual_type = ctypes.c_ulong()
    actual_format = ctypes.c_int()
    nitems = ctypes.c_ulong()
    bytes_after = ctypes.c_ulong()
    prop = ctypes.c_void_p()
    status = x11.XGetWindowProperty(
        dpy, window, atom, 0, 1024, 0, req_type,
        ctypes.byref(actual_type), ctypes.byref(actual_format),
        ctypes.byref(nitems), ctypes.byref(bytes_after), ctypes.byref(prop),
    )
    if status != 0 or not prop.value:
        return 0, 0, b""
    try:
        # XGetWindowProperty returns 32-bit properties in arrays of C unsigned long.
        unit = ctypes.sizeof(ctypes.c_ulong) if actual_format.value == 32 else actual_format.value // 8
        raw = ctypes.string_at(prop.value, nitems.value * unit) if unit > 0 else b""
        return actual_format.value, nitems.value, raw
    finally:
        x11.XFree(prop)


def window_titles(programs: Tuple[str, ...]) -> List[str]:
    """What the open X11 windows of a program are called. Wayland does not expose foreign titles."""
    if not programs or linux_portal.is_wayland() or not os.environ.get("DISPLAY"):
        return []
    x11 = ctypes.CDLL("libX11.so.6")
    x11.XOpenDisplay.argtypes = (ctypes.c_char_p,)
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XCloseDisplay.argtypes = (ctypes.c_void_p,)
    x11.XDefaultRootWindow.argtypes = (ctypes.c_void_p,)
    x11.XDefaultRootWindow.restype = ctypes.c_ulong
    x11.XInternAtom.argtypes = (ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int)
    x11.XInternAtom.restype = ctypes.c_ulong
    x11.XGetWindowProperty.argtypes = (
        ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_long, ctypes.c_long,
        ctypes.c_int, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_int),
        ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p),
    )
    x11.XGetWindowProperty.restype = ctypes.c_int
    x11.XFree.argtypes = (ctypes.c_void_p,)

    dpy = x11.XOpenDisplay(None)
    if not dpy:
        return []
    found: List[str] = []
    try:
        root = x11.XDefaultRootWindow(dpy)
        client_list = x11.XInternAtom(dpy, b"_NET_CLIENT_LIST", 1)
        wm_pid = x11.XInternAtom(dpy, b"_NET_WM_PID", 1)
        net_name = x11.XInternAtom(dpy, b"_NET_WM_NAME", 1)
        utf8 = x11.XInternAtom(dpy, b"UTF8_STRING", 1)
        wm_name = x11.XInternAtom(dpy, b"WM_NAME", 1)
        if not client_list or not wm_pid:
            return []
        fmt, count, raw = _x11_property(x11, dpy, root, client_list)
        if fmt != 32 or not count:
            return []
        windows = (ctypes.c_ulong * count).from_buffer_copy(raw)
        for win in windows:
            pfmt, pcount, praw = _x11_property(x11, dpy, win, wm_pid)
            if pfmt != 32 or not pcount:
                continue
            pid = (ctypes.c_ulong * pcount).from_buffer_copy(praw)[0]
            if not any(name.startswith(programs) for name in _proc_names(int(pid))):
                continue
            title = ""
            if net_name:
                nfmt, _ncount, nraw = _x11_property(x11, dpy, win, net_name, utf8)
                if nfmt == 8 and nraw:
                    title = nraw.decode("utf-8", "ignore").strip()
            if not title and wm_name:
                nfmt, _ncount, nraw = _x11_property(x11, dpy, win, wm_name)
                if nfmt == 8 and nraw:
                    title = nraw.decode("utf-8", "ignore").strip()
            if title:
                found.append(title)
    finally:
        x11.XCloseDisplay(dpy)
    return found


def see_through() -> bool:
    """Whether windows can be see-through. Plain X11 window managers without a compositor draw black instead."""
    if linux_portal.is_wayland() or not os.environ.get("DISPLAY"):
        return True
    x11 = ctypes.CDLL("libX11.so.6")
    x11.XOpenDisplay.argtypes = (ctypes.c_char_p,)
    x11.XOpenDisplay.restype = ctypes.c_void_p
    x11.XCloseDisplay.argtypes = (ctypes.c_void_p,)
    x11.XDefaultScreen.argtypes = (ctypes.c_void_p,)
    x11.XInternAtom.argtypes = (ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int)
    x11.XInternAtom.restype = ctypes.c_ulong
    x11.XGetSelectionOwner.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
    x11.XGetSelectionOwner.restype = ctypes.c_ulong
    dpy = x11.XOpenDisplay(None)
    if not dpy:
        return True
    try:
        # A compositor owns this name for as long as it runs.
        name = x11.XInternAtom(dpy, b"_NET_WM_CM_S%d" % x11.XDefaultScreen(dpy), 0)
        return bool(x11.XGetSelectionOwner(dpy, name))
    finally:
        x11.XCloseDisplay(dpy)


def permissions() -> Dict[str, bool]:
    """Linux has no macOS-style upfront permission list."""
    return {}


def ask_permission(name: str) -> None:
    pass


def prepare_overlay(window_id: int, in_capture: bool) -> bool:
    """Linux does not provide cross-compositor window hiding from screen sharing."""
    return bool(in_capture)


# -- start at sign-in ----------------------------------------------------------------


def starts_at_sign_in() -> Optional[bool]:
    """None when Dash runs from source code, which the desktop cannot autostart."""
    if not getattr(sys, "frozen", False):
        return None
    entry = _autostart_file()
    if not entry.exists():
        return False
    try:
        lines = entry.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return False
    for raw in lines:
        line = raw.strip()
        if "=" not in line or line.startswith("#"):
            continue
        key, _, value = line.partition("=")
        k, v = key.strip(), value.strip().lower()
        if k == "Hidden" and v == "true":
            return False
        if k == "X-GNOME-Autostart-enabled" and v == "false":
            return False
    return True


def start_at_sign_in(wanted: bool) -> None:
    if not getattr(sys, "frozen", False):
        return
    entry = _autostart_file()
    if not wanted:
        entry.unlink(missing_ok=True)
        return
    entry.parent.mkdir(parents=True, exist_ok=True)
    part = entry.with_suffix(".part")
    exec_line = f"{_escape_exec_arg(_exec_target())} --hidden"
    part.write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Dash\n"
        f"Exec={exec_line}\n"
        f"Icon={linux_portal.APP_ID}\n"
        "Terminal=false\n"
        "StartupNotify=false\n"
        "X-GNOME-Autostart-enabled=true\n",
        encoding="utf-8",
    )
    os.replace(part, entry)
