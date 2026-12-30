"""The opening, the pages that flow in, and the few sounds."""

import array
import wave

import pytest
from PySide6.QtCore import Q_ARG, QCoreApplication, QEvent, QMetaObject, QObject

from dash_app.core import paths
from test_interface import app, open_dash, shown, spin  # noqa: F401

READY = {"app.welcomed": True, "app.seen_edition": "meetings"}


@pytest.fixture
def moves(monkeypatch):
    """Says whether this computer wants movement. Machines without a screen often do not."""
    from dash_app.system import desktop

    def say(yes):
        monkeypatch.setattr(desktop, "reduce_motion", lambda: not yes)

    say(True)
    return say


def chime(dash, name="ready"):
    QMetaObject.invokeMethod(dash.window, "chime", Q_ARG("QVariant", name))


def test_the_opening_gives_way_to_the_page(app, settings, played, moves):  # noqa: F811
    from dash_app.ui import shell as module

    settings.update({**READY, "hotkey.double_tap": False})
    dash = module.Shell(app, greet=True)
    try:
        greeting = lambda: dash.window.property("greeting")
        assert greeting() and dash.window.property("covered") and shown(dash, "Session")
        assert spin(app, lambda: not dash.window.property("covered"), 6)
        assert spin(app, lambda: not greeting(), 4)
        assert played == ["opened"] and spin(app, lambda: not shown(dash, "Opening"))
    finally:
        dash._quitting()
        dash.close()


@pytest.mark.parametrize("how", ["asked for less movement", "started with the computer", "a computer without movement"])
def test_no_opening_when_it_would_be_in_the_way(app, settings, played, moves, how):  # noqa: F811
    from dash_app.ui import shell as module

    moves(not how.startswith("a computer"))
    settings.update({**READY, "hotkey.double_tap": False, "app.reduce_motion": how.startswith("asked")})
    dash = module.Shell(app, hidden=how.startswith("started"), greet=not how.startswith("started"))
    try:
        assert not dash.window.property("greeting") and not dash.window.property("covered")
        spin(app, lambda: False, 0.2)
        assert played == []
    finally:
        dash._quitting()
        dash.close()


@pytest.mark.parametrize("state", ["starting", "listening", "hearing"])
def test_dash_makes_no_sound_while_it_listens(open_dash, app, played, state):  # noqa: F811
    dash = open_dash(READY)
    dash.session.state = state
    dash.live.state_changed.emit()
    chime(dash)
    assert played == []
    dash.session.state = "off"
    dash.live.state_changed.emit()
    assert played == ["stopped"]


def test_the_sounds_can_be_switched_off(open_dash, app, played):  # noqa: F811
    dash = open_dash(READY)
    chime(dash)
    dash.settings.set("app.sounds", False)
    chime(dash)
    assert played == ["ready"]


@pytest.mark.parametrize("name", ["opened", "stopped", "ready"])
def test_the_sounds_are_short_and_soft(name):
    with wave.open(str(paths.asset("sounds") / f"{name}.wav")) as file:
        sheet = array.array("h", file.readframes(file.getnframes()))
        assert file.getnframes() / file.getframerate() < 1.2
    assert 0.2 < max(map(abs, sheet)) / 32768 < 0.35 and abs(sheet[-1]) < 40


@pytest.mark.parametrize("moving", [True, False])
def test_only_one_page_is_left_after_going_through_them_quickly(open_dash, app, moves, moving):  # noqa: F811
    moves(moving)
    dash = open_dash(READY)
    for page in ("meetings", "history", "documents", "session", "settings", "history"):
        dash.window.setProperty("page", page)
        spin(app, lambda: False, 0.05)
    spin(app, lambda: False, 1.0)
    # The running app clears away what is gone by itself. Here it has to be asked.
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    pages = [name for name in ("Session", "Meetings", "History", "Documents", "Settings")
             if [item for item in shown(dash, name + "_QML") if isinstance(item, QObject)]]
    assert pages == ["History"]
