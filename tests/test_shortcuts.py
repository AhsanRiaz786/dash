import ctypes
import sys
import time

import pytest

from dash_app.core import envimport, spec
from dash_app.system.chords import MAC_CODES, WINDOWS_CODES, parse
from dash_app.system.hotkeys import Hotkeys


def test_parsing():
    assert str(parse("shift+cmd+g")) == "Shift+Cmd+G"
    assert str(parse("ctrl+alt+left")) == "Ctrl+Alt+Left"
    for bad in ("G", "Shift+G", "Ctrl+Q+W", "Ctrl+", "", "Ctrl+Ä"):
        assert parse(bad) is None
    assert set(WINDOWS_CODES) == set(MAC_CODES)


def test_every_default_and_old_style_shortcut_is_usable():
    assert all(parse(chord) for chord, _ in spec.HOTKEYS.values())
    assert parse(envimport.chord_from_env("<cmd>+<shift>+/"))
    assert parse(envimport.chord_from_env("<cmd>+left"))


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_windows_registers_reports_clashes_and_delivers():
    pressed = []
    keys = Hotkeys(pressed.append, lambda: None)
    failed = keys.set({"one": "Ctrl+Alt+Shift+F11", "same": "Ctrl+Alt+Shift+F11", "bad": "G"})
    assert sorted(failed) == ["bad", "same"]
    rival = Hotkeys(pressed.append, lambda: None)
    assert rival.set({"taken": "Ctrl+Alt+Shift+F11"}) == ["taken"]
    # The message Windows sends when the shortcut is pressed.
    ctypes.WinDLL("user32").PostThreadMessageW(keys._backend._thread_id, 0x0312, 1, 0)
    time.sleep(0.2)
    assert pressed == ["one"]
    keys.stop()
    assert rival.set({"taken": "Ctrl+Alt+Shift+F11"}) == []
    rival.stop()
