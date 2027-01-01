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
    ([CHROME, ZOOM], "Zoom"), (["ZoomVideoCommunications.Zoom_x"], "Zoom"), ([r"C:#Tools#ZoomIt.exe"], None), ([r"C:#Tools#ZoomIt64.exe"], None),
    ([r"C:#Users#sam#AppData#Local#Discord#app-1.0.9#Discord.exe"], "Discord"), (["com.hnc.Discord.helper.Renderer"], "Discord"),
    (["5319275A.WhatsAppDesktop_cv1g1gvanyjgm"], "WhatsApp"), (["net.whatsapp.WhatsApp"], "WhatsApp"),
    (["91750D7E.Slack_8she8kybcnzg4"], "Slack"), (["com.tinyspeck.slackmacgap.helper"], "Slack"), (["TelegramMessengerLLP.TelegramDesktop_t4vj0pshhgkwm"], "Telegram"),
    ([r"C:#Webex#CiscoCollabHost.exe"], "Webex"), (["Cisco-Systems.Spark"], "Webex"), (["com.webex.meetingmanager"], "Webex"), (["com.logmein.goto"], "GoTo"),
    (["com.viber.osx"], "Viber"), (["company.thebrowser.Browser"], "Arc"), (["company.thebrowser.dia"], "Dia"), (["Mozilla.Firefox_n80bbvh6b1yt2"], "Firefox"),
    (["zoom"], "Zoom"), (["zoom.real"], "Zoom"), (["teams-for-linux"], "Teams"), (["google-chrome"], "Chrome"), (["chromium"], "Chrome"), (["firefox"], "Firefox"),
    (["slack"], "Slack"), (["discord"], "Discord"), (["signal-desktop"], "Signal"),
    (["Microsoft.WindowsSoundRecorder_8wekyb3d8bbwe"], None), ([r"C:#Dash#Dash.exe"], None), ([], None)])
def test_the_app_of_a_call_is_known_by_its_name(users, name):
    found = calls.place(users)
    assert (found and found.name) == name


@pytest.mark.parametrize("title, name", [
    ("Meet - abc-defg-hij - Google Chrome", "Google Meet"), ("Meet \u2013 Monday call \u2014 Mozilla Firefox", "Google Meet"),
    ("(2) Meet: abc-defg-hij and 3 more pages - Work - Microsoft\u200b Edge", "Google Meet"), ("Monday call | Microsoft Teams - Google Chrome", "Teams"),
    ("Microsoft Teams and 1 more page - Personal - Microsoft\u200b Edge", "Teams"), ("Zoom Meeting - Brave", "Zoom"), ("Zoom - Google Chrome", "Zoom"),
    ("\U0001f534 Webex Meetings - Google Chrome", "Webex"), ("(4) WhatsApp - Google Chrome", "WhatsApp"), ("WhatsApp Web - Opera", "WhatsApp"),
    ("Discord | General | Friends - Google Chrome", "Discord"), ("\u2022 Discord | @sam - Vivaldi", "Discord"), ("general (Channel) - Acme - Slack - Google Chrome", "Slack"),
    ("Standup | Jitsi Meet - Google Chrome", "Jitsi"), ("my-room | Whereby - Google Chrome", "Whereby"),
    ("How to zoom in - Search - Google Chrome", ""), ("Nice to meet you - Google Chrome", ""), ("New tab - Google Chrome", ""), ("", "")])
def test_the_title_of_the_window_names_the_site(title, name):
    assert calls.site(["Notes - Google Chrome", title]) == name
    assert calls.place([CHROME], [title]).text == (f"{name} call" if name else "Call in Chrome")
    assert calls.place([ZOOM], [title]).text == "Zoom call", "only a browser has sites"


def test_titles_are_read_only_for_the_browser_that_uses_the_microphone(monkeypatch):
    asked = []
    monkeypatch.setattr(desktop, "window_titles", lambda starts: asked.append(starts) or ["Meet - abc"])
    for users in (None, [], [ZOOM], [CHROME, ZOOM]):
        monkeypatch.setattr(desktop, "microphone_users", lambda users=users: users)
        assert calls.look() == (None if users is None else (users, [])) and not asked
    monkeypatch.setattr(desktop, "microphone_users", lambda: [CHROME])
    assert calls.look() == ([CHROME], ["Meet - abc"]) and "chrome.exe" in asked[0]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows tells the titles")
def test_windows_tells_the_title_of_an_open_window():
    import ctypes
    from pathlib import Path

    make = ctypes.windll.user32.CreateWindowExW
    make.restype = ctypes.c_void_p
    # Visible, but it never takes the keyboard and lies outside every screen.
    window = make(0x08000080, "Static", "Meet - test-room", 0x90000000, -9000, -9000, 10, 10, None, None, None, None)
    try:
        assert "Meet - test-room" in windows.window_titles((Path(sys.executable).name.lower(), "python"))
        assert windows.window_titles(("no such program",)) == []
    finally:
        ctypes.windll.user32.DestroyWindow(ctypes.c_void_p(window))


def test_a_site_that_shows_itself_later_is_the_same_call(call):
    call.calls.seen([CHROME], ["New tab"])
    call.clock += 10
    call.calls.seen([CHROME], ["Discord | General"])
    assert call.calls.offer == {"kind": "call", "text": "Discord call"}


def test_the_system_can_be_asked_and_never_complains():
    told = desktop.microphone_users()
    assert told is None or all(isinstance(one, str) for one in told)
    if sys.platform == "win32" or sys.platform == "darwin" and tuple(map(int, platform.mac_ver()[0].split(".")[:2])) >= (14, 2):
        assert told is not None


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_a_new_windows_has_nobody_at_the_microphone(monkeypatch):
    monkeypatch.setattr(windows, "_MICROPHONE", rf"Software\DashTests\none{time.time_ns()}")
    assert desktop.microphone_users() == []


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
    dash = open_dash({"app.welcomed": True, "app.guided": True, "app.seen_edition": "smooth", "audio.download_paused": True})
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


def test_a_new_call_shakes_the_green_tag_before_it_says_which(call, app):  # noqa: F811
    from PySide6.QtGui import QWindow
    from PySide6.QtQuick import QQuickItem

    call.settings.set("app.reduce_motion", False)
    tag = call.window.findChild(QWindow, "tag")
    body = tag.findChild(QQuickItem, "body")
    assert spin(app, tag.isVisible) and spin(app, lambda: not tag.property("flying"), 5)
    call.calls._say({"kind": "call", "text": "Zoom call"})
    assert tag.property("green") and body.property("kind") == "ring"
    assert spin(app, lambda: abs(tag.property("shake")) > 0.3)
    assert spin(app, lambda: body.property("kind") == "call", 4) and spin(app, lambda: tag.property("shake") == 0)
    call.calls._say({"kind": "over", "text": "Is the call over?"})
    assert not tag.property("green") and body.property("kind") == "call", "the end of a call does not shake"
    call.calls._say({})
    call.settings.set("app.reduce_motion", True)
    call.calls._say({"kind": "call", "text": "Zoom call"})
    assert tag.property("green") and tag.property("shake") == 0 and body.property("kind") == "call"
