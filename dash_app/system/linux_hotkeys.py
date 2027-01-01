"""Global keyboard shortcuts on Linux (X11 grabs and Wayland GlobalShortcuts portal)."""

from __future__ import annotations

import ctypes
import os
import queue
import secrets
import select
import sys
import threading
import time
from typing import Callable, Dict, List, Optional, Tuple

from dash_app.core import log
from dash_app.system import linux_portal
from dash_app.system.chords import LINUX_KEYSYMS, Chord, xdg_trigger

_log = log.get("hotkeys")

_DESCRIPTIONS = {
    "listen": "Start or stop listening",
    "text": "Ask about selected text",
    "region": "Ask about part of the screen",
    "screen": "Ask about the whole screen",
    "back": "Previous answer",
    "forward": "Next answer",
    "pin": "Pin or unpin the answer window",
    "hide": "Show or hide the answer window",
    "help": "Show shortcuts",
    "clear": "Clear conversation",
    "groq": "Switch to Groq",
    "gemini": "Switch to Gemini",
}

_KEY_PRESS = 2
_KEY_RELEASE = 3
_GRAB_MODE_ASYNC = 1
_LOCK_MASK = 1 << 1
_CONTROL_MASK = 1 << 2
_MOD1_MASK = 1 << 3  # Alt
_MOD2_MASK = 1 << 4  # NumLock
_MOD4_MASK = 1 << 6  # Super / Logo
_SHIFT_MASK = 1 << 0
_IGNORE_MASKS = (0, _LOCK_MASK, _MOD2_MASK, _LOCK_MASK | _MOD2_MASK)
_MOD_BITS = {"Shift": _SHIFT_MASK, "Ctrl": _CONTROL_MASK, "Alt": _MOD1_MASK, "Cmd": _MOD4_MASK}

_x11_error_lock = threading.Lock()
_x11_had_error = False


class _XKeyEvent(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int),
        ("serial", ctypes.c_ulong),
        ("send_event", ctypes.c_int),
        ("display", ctypes.c_void_p),
        ("window", ctypes.c_ulong),
        ("root", ctypes.c_ulong),
        ("subwindow", ctypes.c_ulong),
        ("time", ctypes.c_ulong),
        ("x", ctypes.c_int),
        ("y", ctypes.c_int),
        ("x_root", ctypes.c_int),
        ("y_root", ctypes.c_int),
        ("state", ctypes.c_uint),
        ("keycode", ctypes.c_uint),
        ("same_screen", ctypes.c_int),
    ]


class _XEvent(ctypes.Union):
    _fields_ = [
        ("type", ctypes.c_int),
        ("xkey", _XKeyEvent),
        ("pad", ctypes.c_long * 24),
    ]


_XERROR_CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)


def _xerror_handler(_dpy, _err) -> int:
    global _x11_had_error
    _x11_had_error = True
    return 0


_XERROR_HANDLER = _XERROR_CB(_xerror_handler)


def _load_x11():
    lib = ctypes.CDLL("libX11.so.6")
    lib.XOpenDisplay.argtypes = (ctypes.c_char_p,)
    lib.XOpenDisplay.restype = ctypes.c_void_p
    lib.XCloseDisplay.argtypes = (ctypes.c_void_p,)
    lib.XDefaultRootWindow.argtypes = (ctypes.c_void_p,)
    lib.XDefaultRootWindow.restype = ctypes.c_ulong
    lib.XConnectionNumber.argtypes = (ctypes.c_void_p,)
    lib.XConnectionNumber.restype = ctypes.c_int
    lib.XKeysymToKeycode.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
    lib.XKeysymToKeycode.restype = ctypes.c_ubyte
    lib.XGrabKey.argtypes = (
        ctypes.c_void_p, ctypes.c_int, ctypes.c_uint, ctypes.c_ulong,
        ctypes.c_int, ctypes.c_int, ctypes.c_int,
    )
    lib.XUngrabKey.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_uint, ctypes.c_ulong)
    lib.XSync.argtypes = (ctypes.c_void_p, ctypes.c_int)
    lib.XPending.argtypes = (ctypes.c_void_p,)
    lib.XPending.restype = ctypes.c_int
    lib.XNextEvent.argtypes = (ctypes.c_void_p, ctypes.POINTER(_XEvent))
    lib.XSetErrorHandler.argtypes = (_XERROR_CB,)
    lib.XSetErrorHandler.restype = ctypes.c_void_p
    if hasattr(lib, "XkbSetDetectableAutoRepeat"):
        lib.XkbSetDetectableAutoRepeat.argtypes = (
            ctypes.c_void_p, ctypes.c_int, ctypes.POINTER(ctypes.c_int),
        )
        lib.XkbSetDetectableAutoRepeat.restype = ctypes.c_int
    return lib


class _Once:
    """A key that is held down sends one press after another. Only the first of them counts."""

    def __init__(self) -> None:
        self._seen: Dict[int, float] = {}   # when a key that is down was last heard of
        self._let_go: Dict[int, float] = {}

    def pressed(self, code: int, now: float) -> bool:
        # After a second of silence the release got lost. Some keyboards also send one with every repeat.
        again = now - self._seen.get(code, -9.0) < 1.0 or now - self._let_go.get(code, -9.0) < 0.05
        self._seen[code] = now
        return not again

    def released(self, code: int, now: float) -> None:
        if self._seen.pop(code, None) is not None:
            self._let_go[code] = now


class _X11Hotkeys:
    """Global shortcuts via X11 XGrabKey; one thread owns the Display connection."""

    managed = False

    def __init__(self, on_press: Callable[[str], None], _on_double_tap: Callable[[], None]) -> None:
        self._on_press = on_press
        self._lock = threading.Lock()
        self._jobs: "queue.Queue" = queue.Queue()
        self._x11 = None
        self._dpy = None
        self._root = 0
        self._grabs: Dict[Tuple[int, int], str] = {}
        self._wake_r = -1
        self._wake_w = -1
        self._thread: Optional[threading.Thread] = None
        self._once = _Once()
        self.unavailable = False

    def _ensure_started(self) -> bool:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return not self.unavailable
            if self.unavailable or not sys.platform.startswith("linux"):
                self.unavailable = True
                return False
            self._wake_r, self._wake_w = os.pipe()
            ready = threading.Event()
            self._thread = threading.Thread(
                target=self._loop, args=(ready,), name="x11-hotkeys", daemon=True
            )
            self._thread.start()
        ready.wait(2.0)
        return not self.unavailable

    def _wake(self) -> None:
        fd = self._wake_w
        if fd >= 0:
            try:
                os.write(fd, b"x")
            except OSError:
                pass

    def _ungrab_all(self) -> None:
        if not self._dpy:
            return
        for code, mask in list(self._grabs):
            for extra in _IGNORE_MASKS:
                self._x11.XUngrabKey(self._dpy, code, mask | extra, self._root)
        self._grabs.clear()
        self._x11.XSync(self._dpy, 0)

    def _grab_one(self, code: int, mask: int) -> bool:
        global _x11_had_error
        done = []
        with _x11_error_lock:
            _x11_had_error = False
            prev = self._x11.XSetErrorHandler(_XERROR_HANDLER)
            try:
                for extra in _IGNORE_MASKS:
                    self._x11.XGrabKey(
                        self._dpy, code, mask | extra, self._root, 0,
                        _GRAB_MODE_ASYNC, _GRAB_MODE_ASYNC,
                    )
                    done.append(mask | extra)
                    self._x11.XSync(self._dpy, 0)
                    if _x11_had_error:
                        break
            finally:
                self._x11.XSetErrorHandler(ctypes.cast(prev, _XERROR_CB) if prev else _XERROR_CB())
        if _x11_had_error:
            for m in done:
                self._x11.XUngrabKey(self._dpy, code, m, self._root)
            self._x11.XSync(self._dpy, 0)
            return False
        return True

    def _apply(self, chords: Dict[str, Chord]) -> List[str]:
        self._ungrab_all()
        if not chords:
            return []
        failed: List[str] = []
        for name, chord in chords.items():
            keysym = LINUX_KEYSYMS.get(chord.key)
            if not keysym:
                failed.append(name)
                continue
            code = int(self._x11.XKeysymToKeycode(self._dpy, keysym))
            if not code:
                failed.append(name)
                continue
            mask = 0
            for mod in chord.modifiers:
                mask |= _MOD_BITS[mod]
            if self._grab_one(code, mask):
                self._grabs[(code, mask)] = name
            else:
                failed.append(name)
        return failed

    def _drain_jobs(self) -> bool:
        """Process queued set/stop requests on the X11 thread. Returns False on stop."""
        while True:
            try:
                chords, reply = self._jobs.get_nowait()
            except queue.Empty:
                return True
            if chords is None:
                self._ungrab_all()
                reply.put([])
                return False
            reply.put(self._apply(chords))

    def _loop(self, ready: threading.Event) -> None:
        try:
            x11 = _load_x11()
            dpy = x11.XOpenDisplay(None)
        except OSError:
            dpy = None
            x11 = None
        if not dpy:
            self.unavailable = True
            ready.set()
            return
        supported = ctypes.c_int(0)
        if hasattr(x11, "XkbSetDetectableAutoRepeat"):
            x11.XkbSetDetectableAutoRepeat(dpy, 1, ctypes.byref(supported))
        self._x11 = x11
        self._dpy = dpy
        self._root = x11.XDefaultRootWindow(dpy)
        xfd = int(x11.XConnectionNumber(dpy))
        ready.set()

        event = _XEvent()
        mask_clean = ~(_LOCK_MASK | _MOD2_MASK)
        try:
            while True:
                if not self._drain_jobs():
                    break
                while self._x11.XPending(self._dpy) > 0:
                    self._x11.XNextEvent(self._dpy, ctypes.byref(event))
                    if event.type == _KEY_RELEASE:
                        self._once.released(event.xkey.keycode, time.monotonic())
                    if event.type != _KEY_PRESS:
                        continue
                    key = (event.xkey.keycode, event.xkey.state & mask_clean)
                    name = self._grabs.get(key)
                    if not name:
                        continue
                    if self._once.pressed(event.xkey.keycode, time.monotonic()):
                        self._on_press(name)
                fds = [self._wake_r] + ([xfd] if xfd >= 0 else [])
                try:
                    ready_fds, _, _ = select.select(fds, [], [], 0.25)
                except (OSError, ValueError):
                    break
                if self._wake_r in ready_fds:
                    try:
                        os.read(self._wake_r, 64)
                    except OSError:
                        break
        finally:
            self._ungrab_all()
            self._x11.XCloseDisplay(self._dpy)
            self._dpy = None

    def set(self, chords: Dict[str, Chord], _double_tap: float) -> List[str]:
        if not chords and self._thread is None:
            return []
        if not self._ensure_started():
            return []
        reply: "queue.Queue[List[str]]" = queue.Queue()
        self._jobs.put((chords, reply))
        self._wake()
        try:
            return reply.get(timeout=2.0)
        except queue.Empty:
            return []

    def stop(self) -> None:
        with self._lock:
            thread, self._thread = self._thread, None
        if thread is not None and thread.is_alive():
            reply: "queue.Queue[List[str]]" = queue.Queue()
            self._jobs.put((None, reply))
            self._wake()
            try:
                reply.get(timeout=2.0)
            except queue.Empty:
                pass
            thread.join(timeout=1.0)
        with self._lock:
            for attr in ("_wake_r", "_wake_w"):
                fd = getattr(self, attr)
                if fd >= 0:
                    try:
                        os.close(fd)
                    except OSError:
                        pass
                    setattr(self, attr, -1)


class _WaylandPortalHotkeys:
    """Global shortcuts on Wayland via org.freedesktop.portal.GlobalShortcuts."""

    _IFACE = "org.freedesktop.portal.GlobalShortcuts"

    def __init__(self, on_press: Callable[[str], None], _on_double_tap: Callable[[], None]) -> None:
        self._on_press = on_press
        self._lock = threading.Lock()
        self._conn = None
        self._session_handle = ""
        self._bound_ids: set = set()
        self._thread: Optional[threading.Thread] = None
        self._stop_flag = False
        self.unavailable = False
        self.managed = False
        self._on_change: Callable[[], None] = lambda: None

    def tell(self, on_change: Callable[[], None]) -> None:
        """Call this when `managed` or `unavailable` has changed."""
        self._on_change = on_change

    def _open_session(self) -> bool:
        conn = None
        try:
            from jeepney import DBusAddress, new_method_call
            from jeepney.io.blocking import open_dbus_connection

            conn = open_dbus_connection("SESSION")
            linux_portal.register_host_app(conn)
            token = f"dash_gs_{secrets.token_hex(6)}"
            sess_token = f"dash_sess_{secrets.token_hex(6)}"
            req_path = linux_portal.request_path(conn, token)
            linux_portal.subscribe_signal(conn, req_path, linux_portal.REQUEST_IFACE, "Response")
            linux_portal.subscribe_signal(conn, linux_portal.PORTAL_PATH, self._IFACE, "Activated")
            addr = DBusAddress(linux_portal.PORTAL_PATH, bus_name=linux_portal.PORTAL_BUS, interface=self._IFACE)
            conn.send_and_get_reply(
                new_method_call(
                    addr,
                    "CreateSession",
                    "a{sv}",
                    ({"handle_token": ("s", token), "session_handle_token": ("s", sess_token)},),
                ),
                timeout=2.0,
            )
            code, results = linux_portal.wait_response(conn, req_path, 5.0, lambda: self._stop_flag)
            if code != 0 or "session_handle" not in results:
                raise RuntimeError("the desktop refused a session")
            raw_handle = results["session_handle"]
            handle = raw_handle[1] if isinstance(raw_handle, tuple) else raw_handle
            self._conn = conn
            self._session_handle = str(handle)
            self.managed = True
            self.unavailable = False
            return True
        except Exception as error:
            _log.info("GlobalShortcuts portal unavailable: %s", error)
            if conn is not None:
                conn.close()
            self.unavailable = True
            self.managed = False
            return False

    def _list_existing(self) -> set:
        from jeepney import DBusAddress, new_method_call

        token = f"dash_ls_{secrets.token_hex(6)}"
        req_path = linux_portal.request_path(self._conn, token)
        linux_portal.subscribe_signal(self._conn, req_path, linux_portal.REQUEST_IFACE, "Response")
        addr = DBusAddress(linux_portal.PORTAL_PATH, bus_name=linux_portal.PORTAL_BUS, interface=self._IFACE)
        self._conn.send_and_get_reply(
            new_method_call(addr, "ListShortcuts", "oa{sv}", (self._session_handle, {"handle_token": ("s", token)})),
            timeout=2.0,
        )
        code, results = linux_portal.wait_response(self._conn, req_path, 3.0, lambda: self._stop_flag)
        if code != 0 or "shortcuts" not in results:
            return set()
        raw = results["shortcuts"]
        items = raw[1] if isinstance(raw, tuple) else raw
        return {entry[0] for entry in items}

    def _register_shortcuts(self, chords: Dict[str, Chord]) -> None:
        from jeepney import DBusAddress, new_method_call

        token = f"dash_bs_{secrets.token_hex(6)}"
        req_path = linux_portal.request_path(self._conn, token)
        linux_portal.subscribe_signal(self._conn, req_path, linux_portal.REQUEST_IFACE, "Response")
        entries = [
            (
                name,
                {
                    "description": ("s", _DESCRIPTIONS.get(name, name)),
                    "preferred_trigger": ("s", xdg_trigger(chord)),
                },
            )
            for name, chord in chords.items()
        ]
        addr = DBusAddress(linux_portal.PORTAL_PATH, bus_name=linux_portal.PORTAL_BUS, interface=self._IFACE)
        self._conn.send_and_get_reply(
            new_method_call(
                addr,
                "BindShortcuts",
                "oa(sa{sv})sa{sv}",
                (self._session_handle, entries, "", {"handle_token": ("s", token)}),
            ),
            timeout=2.0,
        )
        code, results = linux_portal.wait_response(self._conn, req_path, 60.0, lambda: self._stop_flag)
        if code == 0 and "shortcuts" in results:
            raw = results["shortcuts"]
            items = raw[1] if isinstance(raw, tuple) else raw
            self._bound_ids = {entry[0] for entry in items}

    def set(self, chords: Dict[str, Chord], _double_tap: float) -> List[str]:
        with self._lock:
            # Do not tear down the portal session when Desk.release() passes {}.
            if not chords or self._stop_flag or self._thread is not None and self._thread.is_alive():
                return []
            # The desktop may ask the person first. The window must not wait for that answer.
            self._thread = threading.Thread(target=self._serve, args=(dict(chords),), name="portal-hotkeys", daemon=True)
            self._thread.start()
            return []

    def _serve(self, chords: Dict[str, Chord]) -> None:
        """Ask the desktop for the shortcuts, then wait for them. Runs on a thread of its own."""
        if not self._open_session():
            self._on_change()
            return
        try:
            self._bound_ids |= self._list_existing()
            if any(name not in self._bound_ids for name in chords):
                self._register_shortcuts(chords)
        except Exception as error:
            if not self._stop_flag:
                _log.warning("Could not register portal shortcuts: %s", error)
                self.unavailable, self.managed = True, False
        self._on_change()
        self._listen()

    def configure(self) -> bool:
        with self._lock:
            if not self._conn or not self._session_handle:
                return False
            try:
                from jeepney import DBusAddress, new_method_call

                addr = DBusAddress(linux_portal.PORTAL_PATH, bus_name=linux_portal.PORTAL_BUS, interface=self._IFACE)
                self._conn.send(
                    new_method_call(addr, "ConfigureShortcuts", "osa{sv}", (self._session_handle, "", {}))
                )
                return True
            except Exception as error:
                _log.debug("ConfigureShortcuts unavailable: %s", error)
                return False

    def _listen(self) -> None:
        from jeepney import MessageType

        conn = self._conn
        while not self._stop_flag and conn is not None:
            try:
                msg = conn.receive(timeout=0.5)
            except TimeoutError:
                continue
            except Exception:
                break
            if (
                msg.header.message_type == MessageType.signal
                and msg.header.fields.get(2) == self._IFACE
                and msg.header.fields.get(3) == "Activated"
                and len(msg.body) >= 2
                and msg.body[0] == self._session_handle
            ):
                self._on_press(str(msg.body[1]))

    def stop(self) -> None:
        self._stop_flag = True
        thread, self._thread = self._thread, None
        if thread is not None:
            thread.join(timeout=1.0)  # it looks at the flag twice a second
        conn, self._conn = self._conn, None
        self._session_handle = ""
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


class _NoHotkeys:
    unavailable = True
    managed = False

    def set(self, _chords: Dict[str, Chord], _double_tap: float) -> List[str]:
        return []

    def stop(self) -> None:
        pass


def _is_offscreen() -> bool:
    if "PySide6.QtGui" in sys.modules:
        from PySide6.QtGui import QGuiApplication

        app = QGuiApplication.instance()
        if app is not None:
            return app.platformName() == "offscreen"
    return False


class LinuxHotkeys:
    """Selects Wayland GlobalShortcuts portal or X11 key grabs for Linux."""

    def __init__(self, on_press: Callable[[str], None], on_double_tap: Callable[[], None]) -> None:
        if _is_offscreen():
            self._inner = _NoHotkeys()
        elif linux_portal.is_wayland():
            self._inner = _WaylandPortalHotkeys(on_press, on_double_tap)
        else:
            self._inner = _X11Hotkeys(on_press, on_double_tap)

    def tell(self, on_change: Callable[[], None]) -> None:
        if hasattr(self._inner, "tell"):
            self._inner.tell(on_change)

    @property
    def unavailable(self) -> bool:
        return bool(getattr(self._inner, "unavailable", False))

    @property
    def managed(self) -> bool:
        return bool(getattr(self._inner, "managed", False))

    def configure(self) -> bool:
        fn = getattr(self._inner, "configure", None)
        return bool(fn()) if fn else False

    def set(self, chords: Dict[str, Chord], double_tap_seconds: float) -> List[str]:
        return self._inner.set(chords, double_tap_seconds)

    def stop(self) -> None:
        self._inner.stop()
