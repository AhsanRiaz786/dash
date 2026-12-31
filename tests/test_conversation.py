"""The Live page as one conversation, the menu beside it, and choosing who answers."""

import pytest
from PySide6.QtCore import QMetaObject, Q_ARG

from dash_app.core import keys
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.session import Session
from tests.test_interface import app, open_dash, spin  # noqa: F401

READY = {"app.welcomed": True, "app.seen_edition": "meetings"}


def every(item):
    yield item
    for child in item.childItems():
        yield from every(child)


def seen(dash, kind):
    return [one for one in every(dash.window.contentItem())
            if one.metaObject().className().startswith(kind) and one.isVisible()]


def visit(dash, app, name):  # noqa: F811
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", name))
    spin(app, lambda: False, 0.7)


def ask(dash, app, text):  # noqa: F811
    count = len(dash.live.thread)
    dash.live.ask(text)
    assert spin(app, lambda: len(dash.live.thread) == count + 1 and dash.live.turn["status"] == "done")


@pytest.fixture
def talk(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)
    for text in ("What is a hash table?", "What is a queue?", "What is a stack?", "What is a tree?"):
        ask(dash, app, text)
    spin(app, lambda: False, 0.9)
    return dash


def test_every_answer_stays_on_the_page_and_the_newest_shows(talk, app):  # noqa: F811
    lines = seen(talk, "Exchange")
    assert [one.property("turn")["question"] for one in lines] == [
        "What is a hash table?", "What is a queue?", "What is a stack?", "What is a tree?"]
    page = seen(talk, "Session")[0]
    area = next(one for one in seen(talk, "Scroll") if one.property("contentY") is not None)
    assert area.property("contentHeight") > area.height() and area.property("contentY") > 0
    box, last = seen(talk, "Composer")[0], lines[-1]
    bottom = last.mapToItem(page, 0, last.height()).y()
    assert 0 < bottom < box.mapToItem(page, 0, 0).y()  # above the box, never under it
    assert abs(box.mapToItem(page, 0, box.height()).y() - (page.height() - 24)) < 2


def test_no_arrows_and_no_loose_line_above_a_question(talk):
    hints = [one.property("hint") for one in seen(talk, "IconPush")]
    assert "Earlier answer" not in hints and "Later answer" not in hints
    assert hints.count("Ask again") == 1  # only the newest can be asked again
    talk.live.refine("Make it shorter")
    assert not [one for one in seen(talk, "Txt") if one.property("text") == "What is a tree?" and one.property("kind") == "small"]


def test_a_new_topic_empties_the_page(talk, app):  # noqa: F811
    talk.live.clear()
    assert spin(app, lambda: not seen(talk, "Exchange"))
    assert seen(talk, "Composer")


def test_the_box_stays_in_the_smallest_window(talk, app):  # noqa: F811
    talk.window.resize(780, 580)
    spin(app, lambda: False, 0.8)
    page, box = seen(talk, "Session")[0], seen(talk, "Composer")[0]
    area = next(one for one in seen(talk, "Scroll"))
    assert box.mapToItem(page, 0, box.height()).y() <= page.height() and area.height() > 180


@pytest.mark.parametrize("page", ["session", "ask", "meetings", "practice", "history", "documents", "profile", "settings"])
def test_the_start_button_and_feedback_are_on_every_page(open_dash, app, page):  # noqa: F811
    dash = open_dash(READY)
    visit(dash, app, page)
    bar = seen(dash, "Sidebar")[0]
    start = [one for one in every(bar) if one.metaObject().className().startswith("Push") and one.isVisible()]
    tell = [one for one in every(bar) if one.metaObject().className().startswith("Feedback") and one.isVisible()]
    assert len(start) == 1 and start[0].isEnabled() and len(tell) == 1
    assert tell[0].mapToItem(bar, 0, tell[0].height()).y() <= start[0].mapToItem(bar, 0, 0).y()


def test_the_start_button_waits_while_practice_records(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    visit(dash, app, "practice")
    start = next(one for one in every(seen(dash, "Sidebar")[0]) if one.metaObject().className().startswith("Push") and one.isVisible())
    dash.coach._set("recording")
    assert not start.isEnabled()
    dash.coach._set("ready")
    assert start.isEnabled()


@pytest.mark.parametrize("text, mine", [
    ("who am i?", True), ("Who am I", True), ("What's my name?", True), ("Tell me about myself", True),
    ("What do you know about me?", True), ("Sum up my experience", True), ("Introduce myself in two lines", True),
    ("Who am I speaking about in this email?", True), ("What is a hash table?", False),
    ("Is my code correct?", False), ("What is my IP address?", False), ("Who is the king of Denmark?", False)])
def test_questions_about_oneself_use_the_profile(settings, text, mine):
    settings.update({"notes.name": "Sam", "profile.about": "I keep bees."})
    session = Session(settings, Library(None), History(), None, lambda *_: None)
    assert ("bees" in session._question(text, None)[0].text) is mine


def test_only_who_is_set_up_can_be_chosen(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    assert dash.keys.able == [] and not seen(dash, "Switcher")
    keys.put("groq", "mock-good-key")
    dash.keys._refresh()
    assert dash.keys.able == ["groq"] and spin(app, lambda: seen(dash, "Switcher"))
    dash.prefs.set("other.model", "mock-large")
    assert dash.keys.able == ["groq", "other"]


def test_the_models_come_from_the_provider_and_the_choice_counts(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    keys.put("gemini", "mock-good-key")
    dash = open_dash({**READY, "groq.model": "mock-now"})
    dash.keys.look_up("groq")
    assert spin(app, lambda: dash.keys.models.get("groq"))
    offered = [one["id"] for one in dash.keys.choices("groq")]
    assert offered[0] == "mock-now" and len(offered) == len(set(offered)) > 1
    dash.keys.use("groq", offered[1])
    assert dash.settings.get("groq.model") == offered[1]
    dash.keys.use("gemini", "gemini-x")
    assert [dash.settings.get(key) for key in ("provider", "gemini.model", "gemini.fast_model")] == ["gemini", "gemini-x", "gemini-x"]
    dash.keys.use("groq")
    assert dash.settings.get("provider") == "groq" and dash.settings.get("groq.model") == offered[1]
    dash.keys.use("nobody", "x")
    assert dash.settings.get("provider") == "groq"


def test_without_a_connection_the_model_in_use_still_shows(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash({**READY, "groq.model": "mock-now"})
    dash.settings.set("groq.url", "http://127.0.0.1:9")
    heard = []
    dash.keys.tested.connect(lambda *what: heard.append(what))
    dash.keys.look_up("groq")
    assert spin(app, lambda: not dash.keys._listing)
    assert dash.keys.choices("groq")[0]["id"] == "mock-now" and not heard  # and the well known ones after it


def test_models_that_write_no_answers_are_left_out(open_dash):  # noqa: F811
    dash = open_dash(READY)
    dash.keys._models["gemini"] = ["gemini-3.8-pro", "gemini-3.8-flash-image", "gemini-3.8-flash-preview-tts", "gemini-3.8-flash"]
    dash.prefs.set("gemini.model", "gemini-3.8-flash")
    dash.prefs.set("gemini.fast_model", "gemini-3.8-flash")
    assert [one["id"] for one in dash.keys.choices("gemini")] == ["gemini-3.8-flash", "gemini-3.8-pro"]
