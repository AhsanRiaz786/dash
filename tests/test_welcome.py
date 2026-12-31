"""The first start, from the name to the start page."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from test_interface import app, open_dash, spin  # noqa: F401
from test_start import everything, high, seen

from dash_app.core import keys
from dash_app.engine import answers


def words(shell):
    return [one.property("text") for one in seen(shell, "Txt")]


def bubbles(shell, mine):
    return [one for one in seen(shell, "Saying") if one.property("mine") is mine and one.property("text")]


def button(shell):
    """The one that leads on."""
    return max((one for one in seen(shell, "Push") if one.property("text") in ("Skip", "Continue", "Later", "Open Dash")), key=high)


def press(shell, item):
    middle = item.mapToScene(item.boundingRect().center()).toPoint()
    QTest.mouseClick(shell.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle)


def no_reports(shell, app):  # noqa: F811
    """The last question: may Dash send crash reports? It waits for an answer, and a no is asked about once."""
    on(shell, app, "Help make Dash better?")
    leads = lambda: [one for one in seen(shell, "Push") if one.property("text") in ("Skip", "Continue", "Open Dash")]
    assert not leads() and shell.settings.get("app.welcomed") is False
    for text in ("No thanks", "I’m sure, no thanks"):
        press(shell, next(one for one in seen(shell, "Push") if one.property("text") == text))
        spin(app, lambda: False, 0.5)
    assert spin(app, lambda: bool(leads()), 6)
    spin(app, lambda: False, 0.6)
    assert shell.settings.get("help.asked") is True and shell.settings.get("help.reports") is False


def on(shell, app, title):  # noqa: F811
    said = lambda: words(shell) + [one.property("text") for one in bubbles(shell, False)]
    assert spin(app, lambda: any(title in text for text in said())), said()
    spin(app, lambda: False, 0.6)


def test_the_whole_way_by_hand(open_dash, app):  # noqa: F811
    dash = open_dash({"audio.download_paused": True})
    get = dash.settings.get
    on(dash, app, "What should I call you?")
    assert button(dash).property("text") == "Skip"
    for key in (Qt.Key.Key_S, Qt.Key.Key_A, Qt.Key.Key_M):      # the field is ready to type in
        QTest.keyClick(dash.window, key)
    assert spin(app, lambda: get("notes.name").lower() == "sam" and button(dash).property("text") == "Continue")
    QTest.keyClick(dash.window, Qt.Key.Key_Return)
    on(dash, app, "Nice to meet you, sam! Pick my look.")
    assert get("app.theme") == "glass"
    has = lambda one, name: one.metaObject().indexOfProperty(name) >= 0
    tile = lambda place: next(one for one in everything(dash.window.contentItem()) if one.isVisible() and has(one, "first")
                              and has(one, "chosen") and has(one, "index") and one.property("index") == place)
    press(dash, tile(5))
    assert spin(app, lambda: get("app.theme") == "cute")      # the whole window wears it at once
    press(dash, tile(0))
    assert spin(app, lambda: get("app.theme") == "glass")
    press(dash, button(dash))
    on(dash, app, "What can I help you with?")
    cards = {one.property("title"): one for one in seen(dash, "ChoiceCard")}
    press(dash, cards["Meetings"]), press(dash, cards["Interviews"])
    assert spin(app, lambda: get("profile.uses") == "interviews,meetings")
    assert any("Ask before you use it live" in text for text in words(dash))
    press(dash, cards["Interviews"])
    assert spin(app, lambda: get("profile.uses") == "meetings" and button(dash).property("text") == "Continue")
    press(dash, button(dash))
    on(dash, app, "Tell me a little about you")
    assert "What are you preparing for?" not in words(dash)      # not for somebody who only has meetings
    press(dash, next(one for one in seen(dash, "Pill") if one.property("text") == "I lead a team."))
    assert spin(app, lambda: get("profile.about") == "I lead a team.")
    press(dash, button(dash))
    on(dash, app, "Who should answer?")
    assert button(dash).property("text") == "Later"
    for title in ("What should I listen to?", "This is where my answers appear.", "Now try one question."):
        press(dash, button(dash))
        on(dash, app, title)
    assert "What does return on investment mean?" in [one.property("title") for one in seen(dash, "ChoiceCard")]
    press(dash, button(dash))
    no_reports(dash, app)
    press(dash, button(dash))
    assert spin(app, lambda: get("app.welcomed") is True)
    on(dash, app, ", sam")
    assert len(seen(dash, "IdeaRow")) == 3


def test_everything_can_be_skipped(open_dash, app):  # noqa: F811
    dash = open_dash({"audio.download_paused": True})
    on(dash, app, "What should I call you?")
    for _ in range(8):
        press(dash, button(dash))
        spin(app, lambda: False, 0.7)
    no_reports(dash, app)
    press(dash, button(dash))
    assert spin(app, lambda: dash.settings.get("app.welcomed") is True)
    assert dash.settings.get("notes.name") == "" == dash.settings.get("profile.uses")
    assert any(text.startswith("Good ") and "," not in text for text in words(dash))


def test_the_question_about_reports_fits_the_smallest_window(open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 8, "audio.download_paused": True})
    dash.window.resize(780, 580)
    on(dash, app, "Help make Dash better?")
    both = [one for one in seen(dash, "Push") if one.property("text") in ("Yes, help", "No thanks")]
    assert len(both) == 2 and len({one.width() for one in both}) == 1      # neither looks like the right answer
    assert all(44 < high(one) and high(one) + one.height() < 580 for one in both)


@pytest.mark.parametrize("step", range(8))
def test_nothing_is_cut_in_the_smallest_window(open_dash, app, step):  # noqa: F811
    dash = open_dash({"app.welcome_step": step, "audio.download_paused": True, "notes.name": "Bartholomew-Alexander", "profile.uses": "interviews,meetings"})
    dash.window.resize(780, 580)
    spin(app, lambda: False, 1.0)
    # What Dash says stands beside it and above the page, whole, and the button to go on is there.
    guide = min((one for one in seen(dash, "Puff") if one.property("size") > 45), key=high)
    said, = bubbles(dash, False)
    assert said.mapToScene(said.boundingRect().topLeft()).x() >= guide.mapToScene(guide.boundingRect().topLeft()).x() + guide.width()
    assert high(said) >= 44 and high(said) + said.height() <= 200
    assert said.mapToScene(said.boundingRect().topRight()).x() <= 780
    assert high(button(dash)) + button(dash).height() < 580
    for card in seen(dash, "ChoiceCard"):
        text = [one for one in everything(card) if one.metaObject().className().startswith("Txt_") and one.isVisible()]
        assert not [one.property("text") for one in text if one.property("truncated")]


def test_every_service_can_be_chosen(open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 4, "audio.download_paused": True})
    on(dash, app, "Who should answer?")
    cards = {one.property("title"): one for one in seen(dash, "ChoiceCard")}
    assert list(cards) == ["Groq", "Gemini", "OpenAI", "Claude", "Ollama", "More"]
    press(dash, cards["Claude"])
    assert spin(app, lambda: "Your Claude key" in words(dash))
    press(dash, cards["More"])
    assert spin(app, lambda: len(seen(dash, "Pill")) == 6 and "Your OpenRouter key" in words(dash))
    press(dash, next(one for one in seen(dash, "Pill") if one.property("text") == "DeepSeek"))
    assert spin(app, lambda: dash.settings.get("provider") == "deepseek" and "Your DeepSeek key" in words(dash))
    keys.put("deepseek", "mock-good-key", answers.site(dash.settings.get("deepseek.url")))
    dash.keys._refresh()
    assert spin(app, lambda: button(dash).property("text") == "Continue")


def test_the_chat_remembers_and_leads_back(open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 3, "audio.download_paused": True, "notes.name": "Sam", "profile.uses": "interviews,meetings,calls"})
    dash.window.resize(1100, 900)
    on(dash, app, "Tell me a little about you.")
    assert [one.property("text") for one in bubbles(dash, True)] == ["I'm Sam.", "Liquid Glass.", "Interviews, meetings and customer calls."]
    questions = bubbles(dash, False)
    assert [one.property("loud") for one in questions] == [False, False, False, True]
    # Every word can be read at the end, and each bubble is as large as what is in it.
    assert spin(app, lambda: not any(one.property("talking") for one in bubbles(dash, False)))
    assert "Then my answers sound like yours." in words(dash)
    # Pressing an answer goes back to it, and what comes later is out of the chat again.
    press(dash, bubbles(dash, True)[0])
    assert spin(app, lambda: dash.settings.get("app.welcome_step") == 0)
    assert spin(app, lambda: len(bubbles(dash, False)) == 1 and not bubbles(dash, True))


def test_dash_answers_what_happens(open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 2, "audio.download_paused": True})
    on(dash, app, "What can I help you with?")
    press(dash, next(one for one in seen(dash, "ChoiceCard") if one.property("title") == "Classes"))
    assert spin(app, lambda: any("goes by too fast" in one.property("text") for one in bubbles(dash, False)))
    press(dash, button(dash))
    on(dash, app, "Tell me a little about you.")
    assert not any("goes by too fast" in one.property("text") for one in bubbles(dash, False))


def test_the_chat_moves_beside_the_page_when_there_is_room(open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 4, "audio.download_paused": True, "notes.name": "Sam"})
    for width, height, wide in ((780, 580, False), (979, 700, False), (980, 700, True), (1600, 1000, True)):
        dash.window.resize(width, height)
        spin(app, lambda: False, 0.7)
        assert (len(bubbles(dash, False)) > 1) is wide, width
        said = next(one for one in bubbles(dash, False) if one.property("loud"))
        card = min(seen(dash, "ChoiceCard"), key=high)
        left, right = said.mapToScene(said.boundingRect().topRight()), card.mapToScene(card.boundingRect().topLeft())
        assert left.x() <= right.x() if wide else high(said) + said.height() <= high(card), width
        assert high(said) >= 0 and high(said) + said.height() <= height


def test_nothing_is_said_word_by_word_without_motion(open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 0, "app.reduce_motion": True, "audio.download_paused": True})
    on(dash, app, "What should I call you?")
    assert not any(one.property("talking") for one in bubbles(dash, False))
    assert "Hi, I'm Dash. What should I call you?" in words(dash)
