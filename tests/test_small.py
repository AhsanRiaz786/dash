"""The small window, the menus at the question box, speaking into it and chats that are not saved."""

from PySide6.QtCore import Q_ARG, QMetaObject, Qt
from PySide6.QtTest import QTest
from test_interface import app, open_dash, spin  # noqa: F401
from test_start import seen
from test_welcome import press

from dash_app.core import keys

READY = {"app.welcomed": True, "app.seen_edition": "meetings", "app.guided": True, "audio.download_paused": True}


def with_key(open_dash):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)
    return dash


def tap(shell, key):
    QTest.keyClick(shell.window, key)


def rows(shell):
    return [one.property("text") for one in seen(shell, "Txt")]


def test_the_small_window_and_back(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    window = dash.window
    spin(app, lambda: False, 0.8)
    before = window.geometry()
    side = seen(dash, "Sidebar")[0]
    press(dash, next(one for one in seen(dash, "IconPush") if one.property("hint").startswith("Small window")))
    assert spin(app, lambda: window.property("small") and window.width() == 400)
    spin(app, lambda: False, 0.6)
    assert window.flags() & Qt.WindowType.WindowStaysOnTopHint and not side.isVisible()
    assert window.geometry().right() == before.right() and window.geometry().bottom() == before.bottom()
    for one in seen(dash, "Composer") + seen(dash, "IdeaRow"):
        left = one.mapToScene(one.boundingRect().topLeft()).x()
        assert left >= 0 and left + one.width() <= 400
    # A page that needs the room brings the large window back, where it was.
    QMetaObject.invokeMethod(window, "open", Q_ARG("QVariant", "settings"))
    assert spin(app, lambda: not window.property("small") and window.geometry() == before)
    assert not window.flags() & Qt.WindowType.WindowStaysOnTopHint
    assert spin(app, lambda: side.isVisible() and bool(seen(dash, "Settings")))
    spin(app, lambda: False, 0.6)
    QTest.keyClick(window, Qt.Key.Key_J, Qt.KeyboardModifier.ControlModifier)
    assert spin(app, lambda: window.property("small") and window.property("page") == "session")
    spin(app, lambda: False, 0.6)
    QTest.keyClick(window, Qt.Key.Key_J, Qt.KeyboardModifier.ControlModifier)
    assert spin(app, lambda: window.geometry() == before)


def test_pressing_twice_does_not_lose_the_large_window(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    spin(app, lambda: False, 0.6)
    before = dash.window.geometry()
    for _ in range(5):
        QMetaObject.invokeMethod(dash.window, "resize")
        spin(app, lambda: False, 0.05)
    spin(app, lambda: False, 0.9)
    if dash.window.property("small"):
        QMetaObject.invokeMethod(dash.window, "resize")
    assert spin(app, lambda: dash.window.geometry() == before)


def test_the_plus_menu_by_keyboard(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    spin(app, lambda: False, 0.8)
    plus = seen(dash, "PlusMenu")[0]
    press(dash, plus)
    assert spin(app, lambda: plus.property("opened"))
    spin(app, lambda: False, 0.4)
    tap(dash, Qt.Key.Key_Up)                          # the last one, from the first
    tap(dash, Qt.Key.Key_Return)
    assert spin(app, lambda: dash.live.property("secret") is True and not plus.property("opened"))
    press(dash, plus)
    assert spin(app, lambda: "End the unsaved chat" in [row["label"] for row in plus.property("all").toVariant()])
    spin(app, lambda: False, 0.4)
    tap(dash, Qt.Key.Key_Escape)
    assert spin(app, lambda: not plus.property("opened")) and dash.live.property("secret") is True
    press(dash, next(one for one in seen(dash, "Pill") if one.property("text") == "Not saved"))
    assert spin(app, lambda: dash.live.property("secret") is False)


def test_a_chat_without_saving(open_dash, app):  # noqa: F811
    dash = with_key(open_dash)
    done = lambda: (dash.live.property("turn") or {}).get("status") == "done"  # noqa: E731
    saved = lambda: [one.question for one in dash.session.history.find(limit=9)]  # noqa: E731
    dash.live.hide(True)
    dash.live.ask("What is my secret?")
    assert spin(app, done, 10)
    assert dash.live.property("turn")["kept"] is False and saved() == []
    dash.live.ask("And the next one?")                # it still knows what was said
    assert spin(app, lambda: done() and dash.live.property("count") == 2, 10)
    assert len(dash.session.memory) == 2 and saved() == []
    dash.live.clear()                                 # a new chat is an ordinary one again
    assert dash.live.property("secret") is False and len(dash.session.memory) == 0
    dash.live.ask("What is a hash table?")
    assert spin(app, done, 10)
    assert saved() == ["What is a hash table?"]


def test_a_chat_stays_unsaved_when_it_ends_before_its_answer(open_dash, app):  # noqa: F811
    dash = with_key(open_dash)
    dash.live.hide(True)
    dash.live.ask("What is my secret?")
    dash.session.secret = False                       # the switch moved while the answer was on its way
    assert spin(app, lambda: (dash.live.property("turn") or {}).get("status") == "done", 10)
    assert dash.session.history.find(limit=9) == []


def test_speaking_and_sending_share_a_button(open_dash, app):  # noqa: F811
    dash = with_key(open_dash)
    spin(app, lambda: False, 0.8)
    box = seen(dash, "Composer")[0]
    names = lambda: [one.property("name") for one in seen(dash, "LiveIcon")]  # noqa: E731
    asked = []
    dash.dictate.told.connect(lambda text, _icon: asked.append(text))
    assert "mic" in names() and "chevron-right" not in names()
    button = next(one for one in seen(dash, "LiveIcon") if one.property("name") == "mic")
    press(dash, button)                               # without speech files it says what is missing
    assert spin(app, lambda: asked)
    box.setProperty("text", "What is a hash table?")
    assert spin(app, lambda: "chevron-right" in names() and "mic" not in names())
    box.setProperty("text", "   ")
    assert "mic" not in names()                       # spaces are not a question, but somebody is typing


def test_every_menu_opens_and_closes(open_dash, app):  # noqa: F811
    dash = with_key(open_dash)
    spin(app, lambda: False, 0.8)
    who = seen(dash, "Switcher")[0]
    press(dash, who)
    assert spin(app, lambda: who.property("opened"))
    tap(dash, Qt.Key.Key_Escape)
    assert spin(app, lambda: not who.property("opened"))
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", "settings.answers"))
    assert spin(app, lambda: bool(seen(dash, "Pick")) or bool(seen(dash, "Segments")))


def test_an_open_menu_does_not_stay_behind_when_the_window_changes(open_dash, app):  # noqa: F811
    dash = with_key(open_dash)
    spin(app, lambda: False, 0.6)
    for name in ("PlusMenu", "Switcher"):
        menu = seen(dash, name)[0]
        QMetaObject.invokeMethod(menu, "open")
        assert spin(app, lambda: menu.property("opened"))
        QMetaObject.invokeMethod(dash.window, "resize")
        assert spin(app, lambda: not menu.property("opened"))
        spin(app, lambda: False, 0.6)


def test_the_folded_start_button_has_a_ground_of_its_own(open_dash, app):  # noqa: F811
    dash = open_dash({**READY, "app.theme": "signature"})
    spin(app, lambda: False, 0.6)
    side = seen(dash, "Sidebar")[0]
    QMetaObject.invokeMethod(side, "fold")
    assert spin(app, lambda: side.property("folded") == 1)
    spin(app, lambda: False, 0.4)
    picture, x, y = dash.window.grabWindow(), int(side.width() / 2), dash.window.height() - 34
    ratio = picture.devicePixelRatio()
    field, ground = (picture.pixelColor(int(a * ratio), int(y * ratio)) for a in (6, x - 14))
    assert field != ground
