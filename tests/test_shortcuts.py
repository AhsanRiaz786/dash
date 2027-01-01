import ctypes
import sys
import time

import pytest

from dash_app.core import envimport, spec
from dash_app.system.chords import LINUX_KEYSYMS, MAC_CODES, WINDOWS_CODES, XDG_KEYS, parse, xdg_trigger
from dash_app.system.hotkeys import Hotkeys


def test_parsing():
    assert str(parse("shift+cmd+g")) == "Shift+Cmd+G"
    assert str(parse("ctrl+alt+left")) == "Ctrl+Alt+Left"
    assert str(parse("alt+super+l")) == "Alt+Cmd+L"
    assert xdg_trigger(parse("alt+super+l")) == "ALT+LOGO+l"
    for bad in ("G", "Shift+G", "Ctrl+Q+W", "Ctrl+", "", "Ctrl+Ä"):
        assert parse(bad) is None
    assert set(WINDOWS_CODES) == set(MAC_CODES) == set(LINUX_KEYSYMS) == set(XDG_KEYS)


def test_every_default_and_old_style_shortcut_is_usable():
    assert all(parse(chord) for chord, _ in spec.HOTKEYS.values())
    assert parse(envimport.chord_from_env("<cmd>+<shift>+/"))
    assert envimport.chord_from_env("<cmd>+left") == "Cmd+Left"


def test_an_old_shortcut_that_other_apps_need_is_not_brought_in(tmp_path):
    old = tmp_path / "old.txt"
    name = next(entry.env for entry in spec.ALL if entry.key.startswith("hotkey.") and entry.env)
    old.write_text(f"{name}=<ctrl>+c\n", encoding="utf-8-sig")
    found = envimport.read(old, windows=True)
    assert not found.settings and "Ctrl+C belongs to other apps" in found.notes[0]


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


def test_keys_that_belong_to_other_apps_are_refused():
    for taken in ("Ctrl+C", "Ctrl+V", "Alt+Tab", "Cmd+Q", "Alt+F4", "Shift+A"):
        assert parse(taken) is None, taken
    assert str(parse("Ctrl+F9")) == "Ctrl+F9" and str(parse("Ctrl+Alt+C")) == "Ctrl+Alt+C"
