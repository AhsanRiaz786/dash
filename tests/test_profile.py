"""What the person tells Dash about themselves: one page, kept safely, sent only where it belongs."""

import pytest
from PySide6.QtCore import QMetaObject, Q_ARG, QObject, QUrl

from dash_app.core import keys
from dash_app.core.settings import Settings
from dash_app.engine import prompts
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.session import Session
from tests.test_interface import app, open_dash, shown, spin  # noqa: F401

READY = {"app.welcomed": True, "app.seen_edition": "meetings"}


def part(dash, key):
    return next(one for one in shown(dash, "Kept") if one.property("key") == key)


def visit(dash, app, name):  # noqa: F811
    QMetaObject.invokeMethod(dash.window, "open", Q_ARG("QVariant", name))
    spin(app, lambda: False, 0.6)


def write(one, text):
    """As if it was typed: the field changes and says so."""
    one.property("input").setProperty("text", text)
    field = next(item for item in one.findChildren(QObject)
                 if item.metaObject().className().startswith(("Field", "Area")) and item.property("visible"))
    QMetaObject.invokeMethod(field, "edited")


def test_everything_about_the_person_is_on_one_page(open_dash, app):  # noqa: F811
    dash = open_dash({**READY, "notes.name": "Sam", "profile.about": "A cook.", "profile.goal": "A new kitchen",
                      "audio.words": "Nordhavn"})
    visit(dash, app, "profile")
    assert {one.property("key"): one.property("value") for one in shown(dash, "Kept")} == {
        "notes.name": "Sam", "profile.about": "A cook.", "profile.goal": "A new kitchen", "audio.words": "Nordhavn"}
    visit(dash, app, "documents")
    assert spin(app, lambda: not shown(dash, "Kept"))


def test_it_saves_itself_and_never_touches_what_is_being_typed(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    visit(dash, app, "profile")
    about = part(dash, "profile.about")
    write(about, "I lead a team ")
    assert spin(app, lambda: dash.settings.get("profile.about") == "I lead a team")
    assert about.property("value") == "I lead a team "  # the space before the next word stays
    write(about, "I lead a team of six")
    visit(dash, app, "documents")  # gone before the short wait is over
    assert spin(app, lambda: dash.settings.get("profile.about") == "I lead a team of six")


def test_what_was_typed_last_is_kept_when_dash_closes(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    visit(dash, app, "profile")
    write(part(dash, "profile.goal"), "An interview on Friday")
    dash._quitting()
    dash.close()
    assert Settings().get("profile.goal") == "An interview on Friday"


def test_a_deleted_profile_does_not_come_back(open_dash, app):  # noqa: F811
    dash = open_dash({**READY, "notes.name": "Sam", "profile.about": "A cook.", "audio.words": "Nordhavn"})
    visit(dash, app, "profile")
    write(part(dash, "profile.about"), "A cook in a small place")
    assert dash.prefs.forget()
    assert [one.property("value") for one in shown(dash, "Kept")] == [""] * 4
    visit(dash, app, "session")
    spin(app, lambda: False, 0.7)
    assert [dash.settings.get(key) for key in ("notes.name", "profile.about", "profile.goal", "audio.words")] == [""] * 4


def test_one_part_can_be_cleared_and_brought_back(open_dash, app):  # noqa: F811
    dash = open_dash({**READY, "profile.goal": "An interview on Friday"})
    visit(dash, app, "profile")
    goal = part(dash, "profile.goal")
    QMetaObject.invokeMethod(goal, "empty")
    assert dash.settings.get("profile.goal") == "" and goal.property("value") == ""
    dash.prefs.set("profile.goal", "An interview on Friday")  # what Undo does
    assert goal.property("value") == "An interview on Friday"


def test_resetting_the_settings_keeps_who_the_person_is(settings):
    mine = {"notes.name": "Sam", "profile.about": "A cook.", "profile.goal": "A new kitchen", "audio.words": "Nordhavn"}
    settings.update(mine)
    settings.reset()
    assert {key: settings.get(key) for key in mine} == mine


def test_the_name_goes_only_with_questions_about_the_person(settings):
    settings.update({"notes.name": "Samira, Sam", "profile.about": "I keep bees."})
    session = Session(settings, Library(None), History(), None, lambda *_: None)

    def sent(text):
        return session._question(text, None)[0].text

    assert "Their name is Samira.\n" in sent("Tell me about yourself.")
    assert "Samira" not in sent("What is a hash table?")
    settings.set("profile.about", "")
    told = {}
    alone = session._question("Tell me about yourself.", None, told=told)[0].text
    assert told["stranger"] and "Their name is Samira." in alone and "nothing is known about them" in alone


@pytest.mark.parametrize("where", ["about", "goal"])
def test_a_very_long_text_is_cut_where_the_page_says(where):
    long = "x" * (prompts.MOST_OWN + 500)
    asked = prompts.question("Tell me about yourself.", personal=True, passages=[], history=[], style="points",
                             length="short", **{"about": "", "goal": "", where: long})
    assert "x" * prompts.MOST_OWN in asked[0].text and "x" * (prompts.MOST_OWN + 1) not in asked[0].text
    assert "x" * (prompts.MOST_OWN + 1) not in prompts.selection(
        "Tell me about yourself.", about=long, history=[], length="short")[0].text


def test_the_page_says_when_there_is_too_much(open_dash, app):  # noqa: F811
    dash = open_dash({**READY, "profile.about": "x" * 4000, "audio.words": ", ".join(f"Word{n}" for n in range(41))})
    visit(dash, app, "profile")
    assert part(dash, "profile.about").property("over") == ""
    assert part(dash, "audio.words").property("over") == "Dash uses the first 40."
    write(part(dash, "profile.about"), "x" * 4001)
    assert part(dash, "profile.about").property("over") == "Dash uses the first 4,000 characters."


def test_other_pages_lead_to_the_right_place(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    dash.window.setProperty("section", "listening")
    visit(dash, app, "profile.words")
    assert dash.window.property("page") == "profile" and dash.window.property("section") == "listening"
    assert spin(app, lambda: part(dash, "audio.words").property("input").property("activeFocus"))
    part(dash, "notes.name").property("input").forceActiveFocus()
    visit(dash, app, "profile.words")  # also when the page is open already
    assert spin(app, lambda: part(dash, "audio.words").property("input").property("activeFocus"))


def test_the_hint_under_an_answer_opens_the_profile(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)
    dash.live.ask("Tell me about yourself.")
    assert spin(app, lambda: dash.live.turn and dash.live.turn["status"] == "done" and dash.live.turn["stranger"])
    def answers(item):
        return [item] * item.metaObject().className().startswith("Exchange") + [
            found for child in item.childItems() for found in answers(child)]

    assert spin(app, lambda: answers(dash.window.contentItem()))
    QMetaObject.invokeMethod(answers(dash.window.contentItem())[0], "about")
    assert spin(app, lambda: dash.window.property("page") == "profile")


def test_a_file_added_as_a_resume_waits_as_one(open_dash, app, tmp_path):  # noqa: F811
    file = tmp_path / "Sam 2027.txt"
    file.write_text("Shop manager for four years.")
    dash = open_dash(READY)
    url = [QUrl.fromLocalFile(str(file))]
    dash.docs.add(url)
    dash.docs.add_as(url, "resume")
    dash.docs.add(url)
    assert dash.docs._queue == [(file, "resume")]


def test_the_update_button_stays_in_the_menu_until_it_is_in(open_dash, app, monkeypatch):  # noqa: F811
    from dash_app.core.updates import Notice
    dash = open_dash(READY)
    bar, new = shown(dash, "Sidebar")[0], dash.updates
    button = lambda: next(one for one in bar.findChildren(QObject) if one.property("words") == "Get the new Dash" or one.property("words") == "Update Dash")  # noqa: E731
    assert not button().property("shown")
    new._notice = Notice("9.0.0", False, False, "Dash 9.0.0 is ready", "", "", 0, "")
    new._set("offered")
    assert button().property("shown") and new.card
    new.not_now()
    assert button().property("shown") and not new.card
    spin(app, lambda: False, 0.8)
    start, tell = shown(dash, "Push"), shown(dash, "Feedback")[0]
    assert tell.property("y") + tell.property("height") <= button().property("y")  # Feedback, then the update
    assert start
    new._notice = None
    new._set("newest")
    assert not button().property("shown")
