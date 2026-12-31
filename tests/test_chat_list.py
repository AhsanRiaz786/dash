"""The conversations in the menu: naming, pinning, deleting, and the one that is going on."""

import sqlite3

from PySide6.QtCore import QMetaObject, Q_ARG, Qt
from PySide6.QtTest import QTest
from test_interface import app, open_dash, spin  # noqa: F401
from test_start import everything, high, seen
from test_welcome import press

import pytest

from dash_app.core import keys
from dash_app.engine.history import History

READY = {"app.welcomed": True, "app.seen_edition": "meetings", "app.guided": True, "audio.download_paused": True, "app.reduce_motion": True}


@pytest.fixture
def dash(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    history = History()
    for number, question in enumerate(("What is a van?", "What is a bus?", "What is a tram?"), 1):
        history.add("typed", question, "A car.", "groq", 1.0, chat=100 + number)
    history.close()
    dash = open_dash(READY)
    spin(app, lambda: False, 0.9)
    return dash


def entries(dash):
    """The rows from top to bottom, as they are named to a screen reader."""
    side = seen(dash, "Sidebar")[0]
    found = [one for one in everything(side) if one.isVisible() and one.property("title") is not None and one.property("secret") is not None]
    return sorted(found, key=high)


def titles(dash):
    return [one.property("title") for one in entries(dash)]


def dots(dash, row):
    return next(one for one in everything(row) if one.property("icon") == "more")


def choose(dash, app, title, *way):  # noqa: F811
    """Open the menu of a conversation and go to an entry with the keyboard."""
    row = next(one for one in entries(dash) if one.property("title") == title)
    QMetaObject.invokeMethod(dots(dash, row), "clicked")
    spin(app, lambda: False, 0.3)
    for key in (*way, Qt.Key.Key_Return):
        QTest.keyClick(dash.window, key)
    spin(app, lambda: False, 0.3)


def test_names_and_pins_are_kept_with_the_answers(tmp_path):
    history = History(tmp_path / "one.db")
    old, new = history.add("typed", "What is a van?", "A car.", "groq", 1.0), history.add("typed", "What is a bus?", "A car.", "groq", 1.0, chat=7)
    assert history.label(old, name="  My   van ") and history.label(old, pinned=True) and not history.label(99, name="x")
    assert [(title, pinned) for _chat, _newest, title, _used, pinned in history.chats()] == [("My van", 1), ("What is a bus?", 0)]
    gone = history.remove(old)                      # its name goes along, and comes back with it
    assert (gone.name, gone.pinned) == ("My van", True) and not history._db.execute("SELECT * FROM chats").fetchall()
    history.restore(gone)
    assert history.chats()[0][2:5:2] == ("My van", 1)
    history.label(old, name="")
    assert history.chats()[0][2] == "What is a van?"
    history.label(new, name="Secret")
    history.clear()
    assert not history._db.execute("SELECT * FROM chats").fetchall()
    history.close()
    assert b"Secret" not in (tmp_path / "one.db").read_bytes()


def test_names_move_into_the_file_when_it_is_free_again(tmp_path):
    path = tmp_path / "busy.db"
    History(path).close()
    other = sqlite3.connect(path, isolation_level=None)
    other.execute("BEGIN EXCLUSIVE")
    history = History(path)
    history.label(history.add("typed", "What is a van?", "A car.", "groq", 1.0), name="My van")
    other.execute("ROLLBACK")
    other.close()
    assert history.rejoin() and history.chats()[0][2] == "My van"
    history.close()


def test_a_press_opens_a_conversation_and_the_plus_begins_one(dash, app):  # noqa: F811
    assert titles(dash) == ["What is a tram?", "What is a bus?", "What is a van?"]
    press(dash, entries(dash)[1])
    assert spin(app, lambda: dash.window.property("page") == "ask" and len(dash.live.thread) == 1) and dash.live.chat == 102
    assert titles(dash) == ["What is a tram?", "What is a bus?", "What is a van?"]
    spin(app, lambda: False, 0.4)
    QTest.keyClick(dash.window, Qt.Key.Key_N, Qt.KeyboardModifier.ControlModifier)
    assert dash.live.thread == [] and dash.live.chat == 0 and dash.window.property("page") == "ask"


def test_a_conversation_is_named_pinned_and_deleted_by_keyboard(dash, app):  # noqa: F811
    choose(dash, app, "What is a van?", Qt.Key.Key_Down)
    for key in (Qt.Key.Key_M, Qt.Key.Key_Y, Qt.Key.Key_Return):
        QTest.keyClick(dash.window, key)
    assert spin(app, lambda: titles(dash) == ["What is a tram?", "What is a bus?", "my"])
    choose(dash, app, "my")
    assert spin(app, lambda: titles(dash) == ["my", "What is a tram?", "What is a bus?"])
    words = [one.property("text") for one in seen(dash, "Txt")]
    assert "Pinned" in words and "Chats" in words
    choose(dash, app, "my", Qt.Key.Key_Up)
    assert spin(app, lambda: titles(dash) == ["What is a tram?", "What is a bus?"])
    press(dash, next(one for one in seen(dash, "Push") + [t for t in seen(dash, "Txt") if t.property("text") == "Undo"] if one.property("text") == "Undo"))
    assert spin(app, lambda: titles(dash) == ["my", "What is a tram?", "What is a bus?"])


def test_escape_keeps_the_old_name(dash, app):  # noqa: F811
    choose(dash, app, "What is a bus?", Qt.Key.Key_Down)
    QTest.keyClick(dash.window, Qt.Key.Key_X)
    QTest.keyClick(dash.window, Qt.Key.Key_Escape)
    spin(app, lambda: False, 0.3)
    assert titles(dash) == ["What is a tram?", "What is a bus?", "What is a van?"]


def test_an_unsaved_conversation_is_in_the_list_until_it_ends(dash, app):  # noqa: F811
    dash.live.hide(True)
    dash.live.ask("What is a ferry?")
    assert spin(app, lambda: (dash.live.turn or {}).get("status") == "done")
    assert titles(dash)[0] == "What is a ferry?" and entries(dash)[0].property("secret")
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", "meetings"))
    spin(app, lambda: False, 0.5)
    press(dash, entries(dash)[0])
    assert spin(app, lambda: dash.window.property("page") == "ask") and len(dash.live.thread) == 1
    dash.live.clear()
    assert spin(app, lambda: titles(dash) == ["What is a tram?", "What is a bus?", "What is a van?"])


def test_the_list_makes_room_in_a_low_window(dash, app):  # noqa: F811
    dash.window.resize(1000, 580)
    spin(app, lambda: False, 0.5)
    side = seen(dash, "Sidebar")[0]
    places = [one for one in everything(side) if one.property("here") is not None and one.property("pressed") is not None and one.isVisible()]
    tell = seen(dash, "Feedback")[0]
    assert len(places) == 7 and max(high(one) + one.height() for one in places) <= high(tell) + 1
    assert all(b - a >= 42 for a, b in zip(sorted(map(high, places)), sorted(map(high, places))[1:]))
