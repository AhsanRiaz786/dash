"""Windows and macOS offer the same things.

The macOS half runs against small stand-ins for Apple's frameworks, so mistakes in our own
code show up on any computer. A stand-in only knows the names it was given; the workflow
on GitHub runs the same tests, and the packaged app, on real Macs.
"""

import importlib
import inspect
import os
import plistlib
import shutil
import subprocess
import sys
import threading
import time
import types
import wave as wavefile
from pathlib import Path
from unittest.mock import create_autospec

import numpy as np
import pytest

from dash_app.engine import sources
from dash_app.system import chords, linux, linux_hotkeys, linux_portal, linux_sound, mac, windows
from dash_app.system.mac_hotkeys import MacHotkeys

# What a person can do, and what does it on each system.
PARITY = {
    "hear the computer": ("WindowsSystemSound", "MacSystemSound", "LinuxSystemSound"),
    "hear a microphone": ("Microphone", "Microphone", "Microphone"),
}


def functions(module):
    return {name: str(inspect.signature(item)) for name, item in vars(module).items()
            if inspect.isfunction(item) and item.__module__ == module.__name__
            and not name.startswith("_")}


def test_both_systems_offer_the_same_functions():
    win_names = {name: text.replace("_name", "name") for name, text in functions(windows).items()}.keys()
    assert win_names == functions(mac).keys() == functions(linux).keys()
    for name in functions(mac):
        sigs = [inspect.signature(getattr(module, name)) for module in (windows, mac, linux)]
        assert len({len(s.parameters) for s in sigs}) == 1, name
        assert len({s.return_annotation for s in sigs}) == 1, name
    for fact in ("KEY_STORE", "TRAY_PLACE", "MICROPHONE_FIX"):
        values = [getattr(module, fact) for module in (windows, mac, linux)]
        assert all(values) and len(set(values)) == 3, fact


def test_both_systems_have_a_source_for_every_kind_of_sound():
    for names in PARITY.values():
        for name in names:
            kind = getattr(sources, name)
            assert kind.start is not sources.Source.start and kind.stop is not sources.Source.stop


# -- start at sign-in ----------------------------------------------------------------


def test_mac_starts_at_sign_in(tmp_path, monkeypatch):
    monkeypatch.setattr(mac.Path, "home", staticmethod(lambda: tmp_path))
    assert mac.starts_at_sign_in() is None  # not a packaged copy
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", "/Applications/Dash.app/Contents/MacOS/Dash")
    assert mac.starts_at_sign_in() is False
    mac.start_at_sign_in(True)
    assert mac.starts_at_sign_in() is True
    saved = plistlib.loads((tmp_path / "Library/LaunchAgents/io.github.m-faizananwar.dash.plist")
                           .read_bytes())
    assert saved["ProgramArguments"] == ["/Applications/Dash.app/Contents/MacOS/Dash", "--hidden"]
    assert saved["RunAtLoad"] is True and saved["Label"] == "io.github.m-faizananwar.dash"
    mac.start_at_sign_in(False)
    mac.start_at_sign_in(False)
    assert mac.starts_at_sign_in() is False


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_windows_starts_at_sign_in(monkeypatch):
    import winreg

    base = rf"Software\DashTests\{time.time_ns()}"
    monkeypatch.setattr(windows, "_RUN", base + r"\Run")
    monkeypatch.setattr(windows, "_APPROVED", base + r"\Approved")
    assert windows.starts_at_sign_in() is None
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Program Files\Dash\Dash.exe")
    try:
        assert windows.starts_at_sign_in() is False
        windows.start_at_sign_in(True)
        assert windows.starts_at_sign_in() is True
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, windows._RUN) as key:
            assert winreg.QueryValueEx(key, "Dash")[0] == r'"C:\Program Files\Dash\Dash.exe" --hidden'
        # Task Manager's switch counts too, and turning it on here clears it.
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, windows._APPROVED) as key:
            winreg.SetValueEx(key, "Dash", 0, winreg.REG_BINARY, bytes([3]) + bytes(11))
        assert windows.starts_at_sign_in() is False
        windows.start_at_sign_in(True)
        assert windows.starts_at_sign_in() is True
        windows.start_at_sign_in(False)
        windows.start_at_sign_in(False)
        assert windows.starts_at_sign_in() is False
    finally:
        for name in (windows._RUN, windows._APPROVED, base):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, name)
            except OSError:
                pass


# -- macOS with stand-ins --------------------------------------------------------------


def framework(monkeypatch, name, **parts):
    module = types.ModuleType(name)
    vars(module).update(parts)
    monkeypatch.setitem(sys.modules, name, module)
    return module


@pytest.fixture
def quartz(monkeypatch):
    """Enough of Quartz for shortcuts, copying and permissions."""
    state = types.SimpleNamespace(trusted=True, screen=True, held=0, posted=[], handler=None,
                                  asked=[], enabled=[])
    flags = dict(kCGEventFlagMaskCommand=1 << 20, kCGEventFlagMaskShift=1 << 17,
                 kCGEventFlagMaskAlternate=1 << 19, kCGEventFlagMaskControl=1 << 18)

    def tap(_where, _place, _option, _mask, handler, _info):
        if not state.trusted:
            return None
        state.handler = handler
        return "tap"

    framework(
        monkeypatch, "Quartz", **flags, kCGEventKeyDown=10, kCGEventFlagsChanged=12,
        kCGEventTapDisabledByTimeout=-2, kCGEventTapDisabledByUserInput=-1,
        kCGSessionEventTap=1, kCGHeadInsertEventTap=0, kCGEventTapOptionDefault=0,
        kCGKeyboardEventKeycode="code", kCGKeyboardEventAutorepeat="repeat",
        kCGEventSourceStateHIDSystemState=1, kCGHIDEventTap=0, kCFRunLoopDefaultMode="mode",
        CGEventMaskBit=lambda bit: 1 << bit, CGEventTapCreate=tap,
        CGEventTapEnable=lambda _tap, on: state.enabled.append(on),
        CFMachPortCreateRunLoopSource=lambda *_: "source", CFRunLoopGetCurrent=lambda: "loop",
        CFRunLoopAddSource=lambda *_: None, CFRunLoopRunInMode=lambda *_: time.sleep(0.01),
        CGEventGetIntegerValueField=lambda event, field: event[field],
        CGEventGetFlags=lambda event: event["flags"],
        CGEventSourceFlagsState=lambda _state: state.held,
        CGEventCreateKeyboardEvent=lambda _source, code, down: {"code": code, "down": down},
        CGEventSetFlags=lambda event, value: event.update(flags=value),
        CGEventPost=lambda _where, event: state.posted.append(event),
        CGPreflightScreenCaptureAccess=lambda: state.screen,
        CGRequestScreenCaptureAccess=lambda: state.asked.append("screen"))
    framework(monkeypatch, "ApplicationServices", AXIsProcessTrusted=lambda: state.trusted,
              kAXTrustedCheckOptionPrompt="prompt",
              AXIsProcessTrustedWithOptions=lambda options: state.asked.append(options))
    state.flags = flags
    return state


def until(test, seconds=4.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.01)
    return False


def test_mac_shortcuts_fire_once_and_other_keys_pass(quartz):
    pressed, tapped = [], []
    keys = MacHotkeys(pressed.append, lambda: tapped.append(1))
    try:
        assert keys.set({"text": chords.parse("Cmd+Shift+G")}, 0.45) == []
        command, shift = quartz.flags["kCGEventFlagMaskCommand"], quartz.flags["kCGEventFlagMaskShift"]

        def key(code, flags, repeat=0, kind=10):
            return quartz.handler(None, kind, {"code": code, "flags": flags, "repeat": repeat}, None)

        assert key(5, command | shift) is None and pressed == ["text"]
        assert key(5, command | shift, repeat=1) is None and pressed == ["text"]
        assert key(5, command) is not None and key(4, command | shift) is not None
        # Command twice, on its own, brings back the last answer.
        key(55, command, kind=12)
        assert not tapped
        key(55, command, kind=12)
        assert tapped == [1]
        # A key in between means the person was typing.
        key(55, command, kind=12)
        key(8, command)
        key(55, command, kind=12)
        assert tapped == [1]
        # macOS pauses slow taps; Dash turns itself back on.
        quartz.enabled.clear()
        quartz.handler(None, -2, {}, None)
        assert quartz.enabled == [True]
    finally:
        keys.stop()


def test_mac_shortcuts_start_once_the_permission_is_given(quartz):
    quartz.trusted = False
    keys = MacHotkeys(lambda _name: None, lambda: None)
    try:
        started = time.monotonic()
        assert keys.set({"text": chords.parse("Cmd+Shift+G")}, 0) == ["text"]
        assert time.monotonic() - started < 0.5  # the interface must not wait for this
        quartz.trusted = True
        assert keys.set({"text": chords.parse("Cmd+Shift+G")}, 0) == []
    finally:
        keys.stop()


def test_mac_copies_only_after_the_shortcut_is_let_go(quartz):
    quartz.held = quartz.flags["kCGEventFlagMaskShift"]
    threading.Timer(0.15, lambda: setattr(quartz, "held", 0)).start()
    started = time.monotonic()
    mac.press_copy()
    assert time.monotonic() - started >= 0.14
    command = quartz.flags["kCGEventFlagMaskCommand"]
    assert quartz.posted == [{"code": 8, "down": True, "flags": command},
                             {"code": 8, "down": False, "flags": command}]


@pytest.mark.parametrize("answer, allowed", [(0, True), (1, False), (2, False), (3, True)])
def test_mac_permissions(quartz, monkeypatch, answer, allowed):
    device = types.SimpleNamespace(authorizationStatusForMediaType_=lambda _kind: answer)
    framework(monkeypatch, "AVFoundation", AVCaptureDevice=device, AVMediaTypeAudio="soun")
    quartz.screen = False
    assert mac.permissions() == {"screen": False, "accessibility": True, "microphone": allowed}
    opened = []
    monkeypatch.setattr(mac.subprocess, "run", lambda command, **_: opened.append(command[1]))
    for name in ("screen", "accessibility", "microphone"):
        mac.ask_permission(name)
    assert quartz.asked == ["screen", {"prompt": True}]
    assert [address.split("?")[1] for address in opened] == [
        "Privacy_ScreenCapture", "Privacy_Accessibility", "Privacy_Microphone"]


def test_a_blocked_microphone_is_explained(monkeypatch):
    monkeypatch.setattr(sources.desktop, "permissions", lambda: {"microphone": False})
    with pytest.raises(sources.AudioError) as problem:
        sources.Microphone().start(lambda _block: None)
    assert problem.value.kind == "permission" and "Microphone" in problem.value.fix


def test_mac_overlay_stays_above_full_screen_apps(monkeypatch):
    calls = {}

    class Window:
        def __getattr__(self, name):
            return lambda value: calls.__setitem__(name, value)

    view = types.SimpleNamespace(window=lambda: Window())
    framework(monkeypatch, "objc", objc_object=lambda c_void_p: view)
    framework(monkeypatch, "AppKit", NSStatusWindowLevel=25, NSWindowSharingNone=0,
              NSWindowSharingReadOnly=1, NSWindowCollectionBehaviorCanJoinAllSpaces=1,
              NSWindowCollectionBehaviorFullScreenAuxiliary=256)
    monkeypatch.setattr("PySide6.QtGui.QGuiApplication.platformName", lambda: "offscreen")
    assert mac.prepare_overlay(1234, True) and calls == {}  # not a Mac window: hands off
    monkeypatch.setattr("PySide6.QtGui.QGuiApplication.platformName", lambda: "cocoa")
    assert mac.prepare_overlay(1234, True)
    assert calls == {"setLevel_": 25, "setCollectionBehavior_": 257, "setHidesOnDeactivate_": False,
                     "setSharingType_": 1}


@pytest.mark.parametrize("planar", [False, True])
def test_mac_sound_becomes_mono(monkeypatch, planar):
    from dash_app.system import mac_sound

    left, right = np.array([0.2, 0.4], np.float32), np.array([0.4, 0.0], np.float32)
    data = np.concatenate([left, right]) if planar else np.stack([left, right], 1).ravel()
    raw = data.astype(np.float32).tobytes()

    def copy(_block, _start, size, into):
        into[:size] = raw
        return 0, into

    framework(monkeypatch, "CoreMedia", CMSampleBufferGetNumSamples=lambda _b: 2,
              CMSampleBufferGetFormatDescription=lambda _b: "format",
              CMAudioFormatDescriptionGetStreamBasicDescription=lambda _f: (
                  48000.0, 0, 0x21 if planar else 0x1, 8, 1, 8, 2, 32, 0),
              CMSampleBufferGetDataBuffer=lambda _b: "block",
              CMBlockBufferGetDataLength=lambda _b: len(raw), CMBlockBufferCopyDataBytes=copy)
    samples, rate = mac_sound._extract_mono("buffer")
    assert rate == 48000 and np.allclose(samples, [0.3, 0.2])


# -- names people see ------------------------------------------------------------------


def test_shortcuts_are_written_the_way_each_system_writes_them(monkeypatch):
    monkeypatch.setattr(chords.sys, "platform", "darwin")
    assert chords.pretty("Cmd+Shift+G") == "⇧⌘G" and chords.pretty("Ctrl+Cmd+Left") == "⌃⌘←"
    monkeypatch.setattr(chords.sys, "platform", "win32")
    assert chords.pretty("Ctrl+Alt+G") == "Ctrl+Alt+G"


def test_every_piece_of_the_puff_draws():
    from PySide6.QtCore import QSize
    from dash_app.ui import puff
    from dash_app.ui.icons import draw
    pieces = [puff.layer(name) for name in puff.SHAPES] + [puff.mark(side) for side in (16, 32, 40, 256)]
    for picture in pieces:
        image = draw(picture, QSize(64, 64))
        filled = sum(image.pixelColor(x, y).alpha() > 200 for x in range(64) for y in range(64))
        assert 100 < filled < 3900


def test_every_piece_of_clay_draws_and_keeps_its_outline():
    from PySide6.QtCore import QSize
    from dash_app.ui import clay, puff
    from dash_app.ui.icons import draw
    for name in clay.PIECES:
        flat = draw(puff.layer(name), QSize(96, 96))
        lit = clay.draw(name, 96, lambda piece, size: draw(puff.layer(piece), size))
        assert (lit.width(), lit.height()) == (96, 96)
        apart = sum(abs(flat.pixelColor(x, y).alpha() - lit.pixelColor(x, y).alpha()) > 90 for x in range(96) for y in range(96))
        assert apart < 96, name


def test_windows_keeps_the_answer_window_out_of_captures(monkeypatch):
    asked, allowed = [], {0, 0x1, 0x11}

    class Change:
        def __call__(self, _window, value):
            asked.append(value)
            return value in allowed

    monkeypatch.setattr(windows.ctypes, "WinDLL",
                        lambda _name: types.SimpleNamespace(SetWindowDisplayAffinity=Change()),
                        raising=False)
    assert windows.prepare_overlay(7, True) and asked == [0]
    assert windows.prepare_overlay(7, False) and asked == [0, 0x11]
    allowed.remove(0x11)  # an older Windows shows a black area instead
    assert windows.prepare_overlay(7, False) and asked[-2:] == [0x11, 0x1]
    allowed.clear()
    assert not windows.prepare_overlay(7, False)


def test_every_weight_of_the_font_is_found_under_one_name():
    """Some font engines only read the oldest of the names in the file."""
    from PySide6.QtGui import QFont, QFontDatabase, QFontInfo, QFontMetricsF
    from PySide6.QtWidgets import QApplication
    from dash_app.core import paths
    one = QApplication.instance() or QApplication([])     # fonts are only there while an app is running
    assert one
    for file in paths.asset("fonts").glob("*.ttf"):
        assert QFontDatabase.addApplicationFont(str(file)) >= 0
    for family, weights in (("Google Sans Flex", (400, 500, 600, 700)), ("Google Sans Flex 36pt", (500, 600)), ("Geist Mono", (400,))):
        widths = []
        for weight in weights:
            font = QFont(family)
            font.setPixelSize(100)
            font.setWeight(QFont.Weight(weight))
            assert QFontInfo(font).family() == family
            widths.append(QFontMetricsF(font).horizontalAdvance("Good evening"))
        assert family == "Geist Mono" or widths == sorted(set(widths)), family


# -- Linux -----------------------------------------------------------------------------


def test_linux_starts_at_sign_in(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.delenv("APPIMAGE", raising=False)
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    assert linux.starts_at_sign_in() is None
    linux.start_at_sign_in(True)
    assert not (tmp_path / "autostart").exists()

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setenv("APPIMAGE", "/home/user/My Apps/Dash 100%.AppImage")
    assert linux.starts_at_sign_in() is False
    linux.start_at_sign_in(True)
    entry = tmp_path / "autostart/io.github.m-faizananwar.dash.desktop"
    text = entry.read_text(encoding="utf-8")
    assert 'Exec="/home/user/My Apps/Dash 100%%.AppImage" --hidden' in text
    assert linux.starts_at_sign_in() is True
    entry.write_text(text + "Hidden=true\n", encoding="utf-8")
    assert linux.starts_at_sign_in() is False
    linux.start_at_sign_in(False)
    linux.start_at_sign_in(False)
    assert linux.starts_at_sign_in() is False


def test_linux_prepare_overlay_is_honest():
    assert linux.prepare_overlay(0, True) is True
    assert linux.prepare_overlay(0, False) is False


def test_linux_reduce_motion_falls_back_to_kdeglobals(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    (tmp_path / "kdeglobals").write_text(
        "[General]\nfoo=100%\nfoo=200%\n[KDE]\nAnimationDurationFactor=0\n",
        encoding="utf-8",
    )
    assert linux_portal._kde_reduced_motion() is True
    assert linux_portal._unwrap_variant(("v", ("u", 1))) == 1
    assert linux_portal._unwrap_variant(("u", 0)) == 0


@pytest.mark.skipif(sys.platform == "win32", reason="Windows cannot wait for a pipe")
def test_linux_x11_hotkeys_detect_clashes_and_ungrab(monkeypatch):
    calls = []

    class FakeX11:
        def XOpenDisplay(self, _name): return 123
        def XCloseDisplay(self, _dpy): calls.append("close")
        def XDefaultRootWindow(self, _dpy): return 1
        def XConnectionNumber(self, _dpy): return -1
        def XKeysymToKeycode(self, _dpy, sym): return 10 + (sym % 50)
        def XSync(self, _dpy, _discard): pass
        def XPending(self, _dpy): return 0
        def XSetErrorHandler(self, _handler): return None
        def XUngrabKey(self, _dpy, code, mask, _root): calls.append(("ungrab", code, mask))

        def XGrabKey(self, _dpy, code, mask, _root, _owner, _pm, _km):
            calls.append(("grab", code, mask))
            if code == 10 + (ord("g") % 50):
                linux_hotkeys._x11_had_error = True

    monkeypatch.setattr(linux_hotkeys, "_load_x11", lambda: FakeX11())
    monkeypatch.setattr(sys, "platform", "linux")
    backend = linux_hotkeys._X11Hotkeys(lambda _n: None, lambda: None)
    failed = backend.set({
        "ok": chords.parse("Alt+Cmd+L"),
        "taken": chords.parse("Alt+Cmd+G"),
    }, 0.0)
    assert failed == ["taken"]
    assert ("ok" not in failed) and any(c[0] == "grab" for c in calls if isinstance(c, tuple))
    backend.stop()
    assert "close" in calls


def test_linux_wayland_portal_hotkeys_register_and_skip_rebind(monkeypatch):
    sent = []

    class FakeConn:
        unique_name = ":1.42"
        def send_and_get_reply(self, msg, timeout=1.0):
            sent.append((msg.header.fields.get(2), msg.header.fields.get(3)))
            return types.SimpleNamespace(body=[])
        def send(self, msg):
            sent.append((msg.header.fields.get(2), msg.header.fields.get(3)))
        def receive(self, timeout=0.5):
            time.sleep(0.01)
            raise TimeoutError
        def close(self):
            pass

    responses = iter([
        (0, {"session_handle": ("s", "/org/freedesktop/portal/desktop/session/1_42/s1")}),
        (0, {"shortcuts": ("a(sa{sv})", [])}),
        (0, {"shortcuts": ("a(sa{sv})", [("listen", {})])}),
        (0, {"shortcuts": ("a(sa{sv})", [("listen", {})])}),
    ])
    fake_jeepney = types.SimpleNamespace(
        DBusAddress=lambda *a, **kw: (a, kw),
        MessageType=types.SimpleNamespace(signal=4),
        MatchRule=lambda **kw: kw,
        message_bus=types.SimpleNamespace(AddMatch=lambda rule: types.SimpleNamespace(header=types.SimpleNamespace(fields={2: "org.freedesktop.DBus", 3: "AddMatch"}))),
        new_method_call=lambda addr, method, _sig, body: types.SimpleNamespace(
            header=types.SimpleNamespace(fields={2: addr[1]["interface"], 3: method}), body=body),
    )
    fake_blocking = types.SimpleNamespace(open_dbus_connection=lambda _bus: FakeConn())
    monkeypatch.setitem(sys.modules, "jeepney", fake_jeepney)
    monkeypatch.setitem(sys.modules, "jeepney.io.blocking", fake_blocking)
    monkeypatch.setattr(linux_portal, "subscribe_signal", lambda *_a, **_kw: None)
    monkeypatch.setattr(linux_portal, "wait_response", lambda *_a, **_kw: next(responses))
    backend = linux_hotkeys._WaylandPortalHotkeys(lambda _n: None, lambda: None)
    ready = threading.Event()
    backend.tell(ready.set)

    assert backend.set({"listen": chords.parse("Alt+Cmd+L")}, 0.0) == []
    assert ready.wait(5) and backend.managed is True
    assert backend.set({"listen": chords.parse("Alt+Cmd+L")}, 0.0) == []
    assert backend.configure() is True
    methods = [m for _i, m in sent]
    assert methods.count("Register") == 1
    assert methods.count("CreateSession") == 1
    assert methods.count("BindShortcuts") == 1  # skipped on second set()
    assert methods.count("ConfigureShortcuts") == 1
    backend.stop()


def test_linux_sound_unlocks_before_stop():
    order = []

    class FakePulse:
        def pa_threaded_mainloop_lock(self, _ml): order.append("lock")
        def pa_stream_set_state_callback(self, *_a): pass
        def pa_stream_set_read_callback(self, *_a): pass
        def pa_stream_disconnect(self, _s): order.append("stream_disconnect")
        def pa_stream_unref(self, _s): order.append("stream_unref")
        def pa_context_set_state_callback(self, *_a): pass
        def pa_context_disconnect(self, _c): order.append("ctx_disconnect")
        def pa_context_unref(self, _c): order.append("ctx_unref")
        def pa_threaded_mainloop_unlock(self, _ml): order.append("unlock")
        def pa_threaded_mainloop_stop(self, _ml): order.append("stop")
        def pa_threaded_mainloop_free(self, _ml): order.append("free")

    linux_sound._stop_pulse(FakePulse(), object(), object(), object())
    assert order.index("unlock") < order.index("stop") < order.index("free")


def test_linux_shortcuts_do_not_hold_the_window_up(monkeypatch):
    """The desktop asks the person first, and that can take a minute."""
    answer, told = threading.Event(), threading.Event()
    backend = linux_hotkeys._WaylandPortalHotkeys(lambda _n: None, lambda: None)
    backend.tell(told.set)
    monkeypatch.setattr(backend, "_open_session", lambda: answer.wait(20) and False)
    begun = time.monotonic()
    assert backend.set({"listen": chords.parse("Alt+Cmd+L")}, 0.0) == []
    assert time.monotonic() - begun < 2 and not told.is_set()
    answer.set()
    assert told.wait(5)
    backend.stop()


def test_linux_sound_server_that_never_answers(monkeypatch):
    class Silent:
        def __getattr__(self, _name):
            return lambda *_values: 1

        def pa_context_get_state(self, _context):
            return 1

        def pa_threaded_mainloop_wait(self, _loop):
            raise AssertionError("this wait has no time limit")

    monkeypatch.setattr(linux_sound, "_load_libpulse", Silent)
    monkeypatch.setattr(sys, "platform", "linux")
    begun = time.monotonic()
    assert linux_sound.default_device("output", timeout=0.1) == ""
    assert linux_sound.recording_clients(timeout=0.1) is None
    assert not linux_sound.SystemAudioCapture().start(lambda *_values: None, timeout=0.1)
    assert time.monotonic() - begun < 5


def _speakers() -> bool:
    """Is there a PulseAudio with test speakers, as on GitHub's Linux computer?"""
    if not sys.platform.startswith("linux") or not shutil.which("paplay"):
        return False
    told = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True, timeout=10)
    return told.stdout.strip() == "speakers"


@pytest.mark.skipif(not _speakers(), reason="needs a PulseAudio whose default is the test speakers")
def test_linux_hears_what_the_computer_plays(tmp_path):
    tone = tmp_path / "tone.wav"
    wave = (np.sin(np.arange(48000 * 8) * 2 * np.pi * 440 / 48000) * 12000).astype("<i2")
    with wavefile.open(str(tone), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(48000)
        out.writeframes(wave.tobytes())
    heard, source = [], sources.create("system", "")
    playing = subprocess.Popen(["paplay", str(tone)])
    try:
        source.start(heard.append)
        end = time.monotonic() + 6
        while time.monotonic() < end and not any(np.abs(block).max() > 0.1 for block in heard):
            time.sleep(0.05)
    finally:
        source.stop()
        playing.kill()
        playing.wait()
    assert any(np.abs(block).max() > 0.1 for block in heard)


@pytest.mark.parametrize("name, capture, allowed", [
    ("LinuxSystemSound", "linux_sound", "capture_available"), ("MacSystemSound", "mac_sound", "may_record")])
def test_computer_sound_starts_the_way_its_capture_wants(monkeypatch, name, capture, allowed):
    module = importlib.import_module(f"dash_app.system.{capture}")
    made = create_autospec(module.SystemAudioCapture, instance=True, sink_name="", lost=False)
    made.start.return_value = True
    monkeypatch.setattr(module, "SystemAudioCapture", lambda: made)
    monkeypatch.setattr(module, allowed, lambda: True)
    source = getattr(sources, name)()
    source.start(lambda _block: None)   # a wrong argument raises here
    made.start.assert_called_once()
    source.stop()
    made.stop.assert_called_once()


def test_dash_places_its_windows_on_wayland(monkeypatch):
    for name in ("QT_QPA_PLATFORM", "XDG_SESSION_TYPE", "WAYLAND_DISPLAY", "DISPLAY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("PySide6.QtGui.QGuiApplication.platformName", lambda *_: "xcb")
    monkeypatch.setenv("DISPLAY", ":0")
    assert not linux_portal.is_wayland() and linux_portal.window_system() == []       # a plain X11 desktop
    monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
    assert linux_portal.is_wayland()         # shortcuts and pictures still go the Wayland way
    assert linux_portal.window_system() == ["-platform", "xcb;wayland"]
    monkeypatch.setenv("QT_QPA_PLATFORM", "wayland")
    assert linux_portal.window_system() == []       # the person chose something else
    monkeypatch.delenv("QT_QPA_PLATFORM")
    monkeypatch.delenv("DISPLAY")
    assert linux_portal.window_system() == []       # a desktop without X11


def test_wayland_picture_reaches_dash(monkeypatch):
    from PySide6.QtGui import QImage

    from dash_app.ui.bridge.desk import Desk

    whole = QImage(40, 30, QImage.Format.Format_RGB32)
    whole.fill(0xFF3366)
    got, back = [], []

    class Here:
        def run(self, work, then, failed):
            try:
                then(work())
            except Exception as error:
                failed(error)

    for found in (whole, None):
        monkeypatch.setattr(linux_portal, "screenshot", lambda found=found: found)
        assert Desk._portal_grab(Here(), got.append, lambda: back.append(1)) is True
    assert got[0].size() == whole.size() and got[1].isNull() and len(back) == 2


def test_wayland_area_is_cut_from_the_right_screen():
    from PySide6.QtCore import QRect
    from PySide6.QtGui import QImage

    from dash_app.ui.bridge.desk import Desk

    both = QImage(400, 100, QImage.Format.Format_RGB32)  # two screens side by side, drawn at double size
    both.fill(0x0000FF)
    for x in range(200, 400):
        for y in range(100):
            both.setPixel(x, y, 0xFF0000)
    left, right, all_of_it = QRect(-100, 0, 100, 50), QRect(0, 0, 100, 50), QRect(-100, 0, 200, 50)
    for part, colour in ((left, "#0000ff"), (right, "#ff0000")):
        cut = Desk._part_of(both, all_of_it, part)
        assert (cut.width(), cut.height()) == (200, 100)
        assert cut.pixelColor(0, 0).name() == cut.pixelColor(199, 99).name() == colour
    assert Desk._part_of(both, all_of_it, all_of_it).size() == both.size()


def test_wayland_deletes_only_the_picture_it_asked_for(tmp_path):
    old, new = tmp_path / "holiday.png", tmp_path / "Screenshot.png"
    old.write_bytes(b"x")
    os.utime(old, (1_000_000_000, 1_000_000_000))
    begun = time.time()
    new.write_bytes(b"x")
    for one in (old, new, tmp_path / "gone.png"):
        linux_portal._delete_picture(one, begun)
    assert old.exists() and not new.exists()


def test_linux_package_names_the_real_licence():
    about = (Path(__file__).parent.parent / "packaging/linux/io.github.m-faizananwar.dash.metainfo.xml").read_text("utf-8")
    assert "<project_license>LicenseRef-proprietary=" in about and ">MIT<" not in about


def test_a_shortcut_that_is_held_down_counts_once():
    from dash_app.system.linux_hotkeys import _Once

    once = _Once()
    held = [0.0, 0.66] + [0.66 + n * 0.04 for n in range(1, 50)]
    assert [once.pressed(46, at) for at in held].count(True) == 1
    once.released(46, 3.0)
    assert once.pressed(46, 3.2)            # the next press counts again
    once.released(46, 3.25)
    assert not once.pressed(46, 3.251)      # a keyboard that lets go between two repeats
    assert once.pressed(47, 3.26) and once.pressed(46, 9.0)


def test_linux_asks_whether_windows_can_be_see_through(monkeypatch):
    class Callable:
        def __init__(self, answer, seen=None):
            self.answer, self.seen = answer, seen
        def __call__(self, *values):
            if self.seen is not None:
                self.seen.append(values[1])
            return self.answer

    asked = []
    library = types.SimpleNamespace(
        XOpenDisplay=Callable(1), XCloseDisplay=Callable(0), XDefaultScreen=Callable(0),
        XInternAtom=Callable(7, asked), XGetSelectionOwner=Callable(0))
    monkeypatch.setattr(linux.ctypes, "CDLL", lambda _name: library)
    monkeypatch.setattr(linux_portal, "is_wayland", lambda: False)
    monkeypatch.setenv("DISPLAY", ":0")
    assert linux.see_through() is False and asked == [b"_NET_WM_CM_S0"]
    library.XGetSelectionOwner = Callable(42)
    assert linux.see_through() is True
    library.XGetSelectionOwner = Callable(0)
    monkeypatch.setattr(linux_portal, "is_wayland", lambda: True)
    assert linux.see_through() is True
