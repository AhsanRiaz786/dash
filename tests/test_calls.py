"""Dash notices that a call began, offers to listen once, and never insists."""

import platform
import sys
import time

import pytest

from dash_app.system import calls, desktop, windows
from test_interface import app, open_dash, spin  # noqa: F401

ZOOM, CHROME = r"C:#Program Files#Zoom#bin#Zoom.exe", r"C:#Program Files#Google#Chrome#Application#chrome.exe"


@pytest.mark.parametrize("users, name", [
    ([ZOOM], "Zoom"), (["us.zoom.xos"], "Zoom"), (["MSTeams_8wekyb3d8bbwe"], "Teams"), (["com.microsoft.teams2"], "Teams"),
    ([CHROME], "Chrome"), (["com.google.Chrome.helper"], "Chrome"), (["com.apple.WebKit.GPU"], "Safari"), (["com.microsoft.edgemac.helper"], "Edge"),
    ([CHROME, ZOOM], "Zoom"), (["Microsoft.WindowsSoundRecorder_8wekyb3d8bbwe"], None), ([r"C:#Dash#Dash.exe"], None), ([], None)])
def test_the_app_of_a_call_is_known_by_its_name(users, name):
    found = calls.place(users)
    assert (found and found.name) == name


def test_the_system_can_be_asked_and_never_complains():
    told = desktop.microphone_users()
    assert told is None or all(isinstance(one, str) for one in told)
    if sys.platform == "win32" or sys.platform == "darwin" and tuple(map(int, platform.mac_ver()[0].split(".")[:2])) >= (14, 2):
        assert told is not None


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_windows_says_who_has_the_microphone_open(monkeypatch):
    import winreg

    place = rf"Software\DashTests\{time.time_ns()}"
    monkeypatch.setattr(windows, "_MICROPHONE", place)
    now, ago = (int((moment + 11_644_473_600) * 10_000_000) for moment in (time.time(), time.time() - 400 * 86400))
    entries = {rf"NonPackaged\{ZOOM}": (now, 0), "MSTeams_8wekyb3d8bbwe": (now, now + 5), rf"NonPackaged\{CHROME}": (ago, 0), "Empty": None}
    try:
        for name, times in entries.items():
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"{place}\{name}") as entry:
                for label, value in zip(("LastUsedTimeStart", "LastUsedTimeStop"), times or ()):
                    winreg.SetValueEx(entry, label, 0, winreg.REG_QWORD, value)
        assert windows.microphone_users() == [ZOOM]
    finally:
        for name in [*entries, "NonPackaged", ""]:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, rf"{place}\{name}".rstrip("\\"))
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, r"Software\DashTests")


@pytest.fixture
def call(open_dash, monkeypatch):  # noqa: F811
    """A Dash whose clock and whose list of apps the test decides."""
    dash = open_dash({"app.welcomed": True, "app.guided": True, "app.seen_edition": "hello", "audio.download_paused": True})
    dash.calls._timer.setInterval(10_000_000)
    dash.clock, dash.started = 1000.0, []
    dash.calls._clock = lambda: dash.clock
    monkeypatch.setattr(dash.session, "start", lambda: dash.started.append("start"))
    monkeypatch.setattr(dash.session, "stop", lambda: dash.started.append("stop"))

    def goes(users, seconds):
        for _ in range(int(seconds // 3) + 1):
            dash.calls.seen(users)
            dash.clock += 3
        return dash.calls.offer

    dash.goes = goes
    return dash


def listening(dash, on):
    dash.session.state = "listening" if on else "off"
    dash.live.state_changed.emit()


def test_a_call_is_offered_once_and_a_yes_starts(call):
    assert call.goes([], 9) == {} and call.goes([ZOOM], 0) == {}
    assert call.goes([ZOOM], 6) == {"kind": "call", "text": "Zoom call"}
    call.calls.accept()
    assert call.started == ["start"] and call.goes([ZOOM], 60) == {}


def test_a_no_counts_for_the_next_call_too_but_not_for_ever(call):
    assert call.goes([ZOOM], 9)
    call.calls.dismiss()
    assert call.goes([ZOOM], 120) == {} and call.goes([], 30) == {} and call.goes([ZOOM], 30) == {}
    call.goes([], 1900)
    assert call.goes([ZOOM], 9)["kind"] == "call"
    assert not call.started


def test_an_offer_nobody_answers_goes_away(call):
    assert call.goes([ZOOM], 9)
    assert call.goes([ZOOM], 60) == {} and call.goes([ZOOM], 300) == {}


def test_a_short_voice_message_is_not_a_call(call):
    assert call.goes([CHROME], 5) == {} and call.goes([], 60) == {}
    assert call.goes([CHROME], 12)["text"] == "Call in Chrome"


def test_the_end_of_a_call_is_noticed_and_a_yes_stops(call, app):  # noqa: F811
    call.goes([ZOOM], 9)
    listening(call, True)
    assert call.goes([ZOOM], 60) == {} and call.goes([], 30) == {}
    assert call.goes([ZOOM], 6) == {} and call.goes([], 48)["kind"] == "over"
    assert call.goes([ZOOM], 3) == {}, "it was only a pause"
    assert call.goes([], 48)["kind"] == "over"
    call.calls.accept()
    assert spin(app, lambda: call.started == ["stop"])


def test_listening_without_a_call_is_never_interrupted(call):
    listening(call, True)
    assert call.goes([], 600) == {}
    assert call.goes([ZOOM], 60) == {}, "it listens already"
    listening(call, False)


def test_it_can_be_switched_off(call, app):  # noqa: F811
    assert call.goes([ZOOM], 9)
    call.settings.set("calls.notice", False)
    assert spin(app, lambda: call.calls.offer == {} and not call.calls._timer.isActive())
    call.settings.set("calls.notice", True)
    assert spin(app, call.calls._timer.isActive)


def test_the_tag_shows_the_offer_even_when_it_is_switched_off(call, app):  # noqa: F811
    from PySide6.QtGui import QWindow

    call.settings.set("tag.on", False)
    tag = call.window.findChild(QWindow, "tag")
    assert spin(app, lambda: not tag.isVisible())
    call.goes([ZOOM], 9)
    assert spin(app, tag.isVisible)
    call.calls.dismiss()
    assert spin(app, lambda: not tag.isVisible())
