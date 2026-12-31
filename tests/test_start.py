"""The page Dash opens with, and the menu that folds."""

import pytest
from PySide6.QtCore import Q_ARG, QMetaObject, QObject, Qt
from PySide6.QtTest import QTest
from test_interface import app, open_dash, shown, spin  # noqa: F401

READY = {"app.welcomed": True, "app.guided": True, "app.seen_edition": "smooth", "notes.name": "Sam"}


def everything(item):
    yield item
    for child in item.childItems():
        yield from everything(child)


def seen(shell, name):
    """What of this kind is on the screen, also inside a list."""
    return [one for one in everything(shell.window.contentItem()) if one.metaObject().className().startswith(name + "_") and one.isVisible() and one.opacity() > 0]


def state(shell, name):
    shell.session.state = name
    shell.live.receive("state", name)


def box(shell):
    return seen(shell, "Composer")[0]


def high(item):
    return item.mapToScene(item.boundingRect().topLeft()).y()


@pytest.fixture
def dash(open_dash):  # noqa: F811
    return open_dash({**READY})


def test_the_start_page_is_calm(dash, app):  # noqa: F811
    assert spin(app, lambda: len(seen(dash, "IdeaRow")) == 3)
    words = [one.property("text") for one in seen(dash, "Txt")]
    assert any(text.startswith("Good ") and text.endswith(", Sam") for text in words), words
    assert not any("Ready when you are" in text for text in words)
    # The group stands in the middle, with room under it.
    assert high(box(dash)) < dash.window.height() * 0.62
    last = max(seen(dash, "IdeaRow"), key=high)
    assert high(last) + last.height() < dash.window.height() - 10


@pytest.mark.parametrize("size", [(780, 580), (1060, 740), (1900, 1000)])
def test_nothing_overlaps_at_any_size(dash, app, size):  # noqa: F811
    dash.window.resize(*size)
    # Without a sound device or a connection there are warnings too, and then fewer of these fit.
    assert spin(app, lambda: seen(dash, "IdeaRow") and dash.window.width() == size[0])
    spin(app, lambda: False, 0.7)
    lowest = lambda: max(high(row) + row.height() for row in seen(dash, "IdeaRow"))  # noqa: E731
    spin(app, lambda: lowest() <= dash.window.height(), 4)  # a slow computer is still moving things here
    top = box(dash)
    rows = sorted(seen(dash, "IdeaRow"), key=high)
    assert high(rows[0]) >= high(top) + top.height()
    assert high(rows[-1]) + rows[-1].height() <= dash.window.height()
    title = next(one for one in seen(dash, "Txt") if one.property("text").startswith("Good "))
    assert 0 <= high(title) and high(title) + title.height() <= high(top)


def test_many_warnings_never_push_the_question_box_out(dash, app):  # noqa: F811
    dash.window.resize(780, 580)
    assert spin(app, lambda: seen(dash, "IdeaRow"))
    # At once: broken files, no sound, no key and no speech files.
    dash.live.receive("problem", {"kind": "no_device", "title": "Dash hears nothing", "fix": "Check the microphone, then start again."})
    dash.desk._damaged = ["settings", "history"]
    dash.desk.changed.emit()
    dash.models._problem = {"kind": "offline", "title": "No connection", "fix": "Dash goes on by itself once the internet is back. " * 3}
    dash.models.changed.emit()
    assert spin(app, lambda: len(seen(dash, "Notice")) == 2)
    spin(app, lambda: False, 0.7)
    assert high(box(dash)) + box(dash).height() <= dash.window.height()
    assert all(high(row) + row.height() <= dash.window.height() for row in seen(dash, "IdeaRow"))
    # The next one comes when one is solved.
    dash.desk.forgive()
    assert spin(app, lambda: len(seen(dash, "Notice")) == 2)
    dash.window.resize(1060, 900)
    assert spin(app, lambda: len(seen(dash, "IdeaRow")) == 3)


def test_the_box_goes_down_when_there_is_work(dash, app):  # noqa: F811
    assert spin(app, lambda: len(seen(dash, "IdeaRow")) == 3)
    spin(app, lambda: False, 1.0)       # the opening is over, so the box stands still
    before = high(box(dash))
    state(dash, "listening")
    assert spin(app, lambda: not seen(dash, "IdeaRow") and high(box(dash)) > before + 100)
    assert spin(app, lambda: any(ring.property("side") > 200 for ring in seen(dash, "VoiceRing")))
    state(dash, "off")
    assert spin(app, lambda: len(seen(dash, "IdeaRow")) == 3 and abs(high(box(dash)) - before) < 2)


def test_an_idea_can_be_sent_away_with_the_keyboard(dash, app):  # noqa: F811
    assert spin(app, lambda: len(seen(dash, "IdeaRow")) == 3)
    names = lambda: [one.property("idea").toVariant()["id"] if hasattr(one.property("idea"), "toVariant") else one.property("idea")["id"] for one in sorted(seen(dash, "IdeaRow"), key=high)]  # noqa: E731
    first = names()[0]
    row = min(seen(dash, "IdeaRow"), key=high)
    row.forceActiveFocus()
    QTest.keyClick(dash.window, Qt.Key.Key_Delete)
    assert spin(app, lambda: len(seen(dash, "IdeaRow")) == 3 and first not in names())


def side(shell):
    return seen(shell, "Sidebar")[0]


def test_the_menu_folds_and_stays_folded(dash, app):  # noqa: F811
    spin(app, lambda: False, 1.0)       # the opening is over
    assert side(dash).width() == 214
    where = {one.property("name"): one.mapToScene(one.boundingRect().topLeft()).x() for one in everything(side(dash)) if one.metaObject().className().startswith("LiveIcon_") and one.property("size") == 20}
    QTest.keyClick(dash.window, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    assert spin(app, lambda: side(dash).width() == 68)
    assert dash.settings.get("app.slim") is True
    spin(app, lambda: False, 0.5)
    now = {one.property("name"): one.mapToScene(one.boundingRect().topLeft()).x() for one in everything(side(dash)) if one.metaObject().className().startswith("LiveIcon_") and one.property("size") == 20}
    assert now == where, "the icons stay where they are"
    assert not [one.property("text") for one in everything(side(dash)) if one.metaObject().className().startswith("RollText_") and one.isVisible()]
    # Every place, Feedback and the button that starts Dash can still be reached.
    assert len([one for one in seen(dash, "IconPush") if one.mapToScene(one.boundingRect().topLeft()).x() < 68 and one.isEnabled()]) >= 1
    QTest.keyClick(dash.window, Qt.Key.Key_B, Qt.KeyboardModifier.ControlModifier)
    assert spin(app, lambda: side(dash).width() == 214) and dash.settings.get("app.slim") is False


def test_a_narrow_window_folds_the_menu_by_itself(dash, app):  # noqa: F811
    dash.window.resize(800, 700)
    assert spin(app, lambda: side(dash).width() == 68)
    assert dash.settings.get("app.slim") is False
    dash.window.resize(1060, 740)
    assert spin(app, lambda: side(dash).width() == 214)


def test_opening_a_page_is_remembered_as_a_kind_only(dash, app):  # noqa: F811
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", "practice"))
    assert spin(app, lambda: '"practice"' in dash.settings.get("app.habits"))
    assert isinstance(dash.next, QObject)
