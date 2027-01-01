"""The bar in front of other apps, the menus at the question box, speaking into it and chats that are not saved."""

from PySide6.QtCore import Q_ARG, QMetaObject, Qt
from PySide6.QtTest import QTest
from test_interface import app, open_dash, spin  # noqa: F401
from test_start import seen
from test_welcome import press

from dash_app.core import keys

READY = {"app.welcomed": True, "app.seen_edition": "smooth", "app.guided": True, "audio.download_paused": True}


def with_key(open_dash):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)
    return dash


def tap(shell, key):
    QTest.keyClick(shell.window, key)


def rows(shell):
    return [one.property("text") for one in seen(shell, "Txt")]


def inside(shell, kind):
    found, stack = [], [shell.bar.contentItem()]
    while stack:
        one = stack.pop()
        if one.isVisible():
            found += [one] if one.metaObject().className().startswith(kind + "_") else []
            stack += one.childItems()
    return found


def shrink(dash, app):
    QMetaObject.invokeMethod(dash.window, "shrink")
    assert spin(app, lambda: dash.bar.isVisible() and not dash.window.isVisible())
    spin(app, lambda: False, 0.5)


def test_the_bar_and_back(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    window, bar = dash.window, dash.bar
    spin(app, lambda: False, 0.8)
    before = window.geometry()
    press(dash, next(one for one in seen(dash, "IconPush") if one.property("hint").startswith("Small window")))
    assert spin(app, lambda: bar.isVisible() and not window.isVisible())
    spin(app, lambda: False, 0.6)
    assert bar.flags() & Qt.WindowType.WindowStaysOnTopHint and bar.flags() & Qt.WindowType.FramelessWindowHint
    box = inside(dash, "Composer")[0]
    for one in inside(dash, "PlusMenu") + inside(dash, "Scope") + inside(dash, "Pill") + inside(dash, "Switcher"):
        left = one.mapToItem(box, one.boundingRect().topLeft()).x()
        assert left >= 0 and left + one.width() <= box.width()
    # Clicks above the bar belong to the app below it.
    assert 0 < bar.mask().boundingRect().height() < bar.height() / 2
    QTest.keyClick(bar, Qt.Key.Key_J, Qt.KeyboardModifier.ControlModifier)
    assert spin(app, lambda: window.isVisible() and not bar.isVisible())
    assert window.geometry() == before


def test_a_page_that_needs_room_brings_the_window_back(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    shrink(dash, app)
    QMetaObject.invokeMethod(dash.bar, "open", Q_ARG("QVariant", "documents"))
    assert spin(app, lambda: dash.window.isVisible() and not dash.bar.isVisible())
    assert dash.window.property("page") == "documents"
    shrink(dash, app)
    dash.show("settings")                             # from the menu beside the clock
    assert spin(app, lambda: dash.window.isVisible() and not dash.bar.isVisible())


def test_the_bar_answers_and_the_answer_window_stays_quiet(open_dash, app):  # noqa: F811
    dash = with_key(open_dash)
    shrink(dash, app)
    bar = dash.bar
    inside(dash, "Composer")[0].setProperty("text", "What is a hash table?")
    QTest.keyClick(bar, Qt.Key.Key_Return)
    assert spin(app, lambda: (dash.live.property("turn") or {}).get("status") == "done", 10)
    spin(app, lambda: False, 0.8)
    assert bar.property("spread") and inside(dash, "Exchange") and not dash.overlay.isVisible()
    QTest.keyClick(bar, Qt.Key.Key_Escape)            # first the conversation closes, then the bar
    assert spin(app, lambda: not inside(dash, "Exchange")) and bar.isVisible()
    QTest.keyClick(bar, Qt.Key.Key_Escape)
    assert spin(app, lambda: not bar.isVisible()) and not dash.window.isVisible()
    dash._pressed("bar")                              # and the key brings it back from any app
    assert spin(app, lambda: bar.isVisible())
    dash._pressed("hide")
    assert spin(app, lambda: not bar.isVisible())
    dash._pressed("hide")
    assert spin(app, lambda: bar.isVisible())


def test_the_bar_stays_on_its_screen(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    room = dash.desk.room(app.primaryScreen().name())
    for x, y in ((0, 0), (1, 1), (0.5, 0.5), (1, 0)):
        dash.settings.set("bar.x", x)
        dash.settings.set("bar.y", y)
        shrink(dash, app)
        for kind in ("Composer", "Segments"):
            one = inside(dash, kind)[0]
            top = one.mapToGlobal(one.boundingRect().topLeft())
            end = one.mapToGlobal(one.boundingRect().bottomRight())
            assert room.left() <= top.x() and room.top() <= top.y(), (x, y, kind)
            assert end.x() <= room.right() + 1 and end.y() <= room.bottom() + 1, (x, y, kind)
        QMetaObject.invokeMethod(dash.bar, "grow")
        assert spin(app, lambda: dash.window.isVisible() and not dash.bar.isVisible())


def test_going_back_and_forth_quickly_leaves_one_window(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    spin(app, lambda: False, 0.6)
    before = dash.window.geometry()
    for _ in range(4):
        QMetaObject.invokeMethod(dash.window, "shrink")
        spin(app, lambda: False, 0.04)
        QMetaObject.invokeMethod(dash.bar, "grow")
        spin(app, lambda: False, 0.04)
    assert spin(app, lambda: dash.window.isVisible() and not dash.bar.isVisible())
    assert dash.window.geometry() == before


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
    def icons(item):
        return [item] * item.metaObject().className().startswith("LiveIcon_") + [
            found for child in item.childItems() for found in icons(child)]

    names = lambda: [one.property("name") for one in icons(box) if one.isVisible()]  # noqa: E731
    asked = []
    dash.dictate.told.connect(lambda text, _icon: asked.append(text))
    assert spin(app, lambda: "mic" in names() and "chevron-right" not in names(), 4), names()
    button = next(one for one in icons(box) if one.property("name") == "mic")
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


def test_the_menus_of_the_bar_open_inside_its_window(open_dash, app):  # noqa: F811
    dash = with_key(open_dash)
    shrink(dash, app)
    for name in ("PlusMenu", "Scope", "Switcher"):
        menu = inside(dash, name)[0]
        QMetaObject.invokeMethod(menu, "open")
        assert spin(app, lambda: menu.property("opened"))
        assert dash.bar.mask().isEmpty() or dash.bar.mask().boundingRect().height() == dash.bar.height()
        tap_bar(dash, Qt.Key.Key_Escape)
        assert spin(app, lambda: not menu.property("opened")) and dash.bar.isVisible()


def tap_bar(dash, key):
    QTest.keyClick(dash.bar, key)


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


def test_the_menu_folds_in_a_narrow_window_from_every_page(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    spin(app, lambda: False, 0.8)
    side = seen(dash, "Sidebar")[0]
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", "settings.privacy"))
    for width, menu in ((1500, 214), (790, 68), (1060, 214), (790, 68)):
        dash.window.resize(width, 640)
        assert spin(app, lambda: side.width() == menu, 2), (width, side.width())


def test_a_page_made_in_the_background_marks_what_is_chosen(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", "settings.general"))
    spin(app, lambda: False, 3.5)                     # the other sections are built meanwhile
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", "settings.answers"))
    assert spin(app, lambda: bool(seen(dash, "Segments")))
    row = seen(dash, "Segments")[0]
    glide = next(one for one in row.childItems() if one.property("built") is not None)
    assert spin(app, lambda: glide.isVisible() and glide.width() > 30, 3)        # it glides there
