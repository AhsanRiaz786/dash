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


def button(shell):
    """The one that leads on."""
    return max((one for one in seen(shell, "Push") if one.property("text") in ("Skip", "Continue", "Later", "Open Dash")), key=high)


def press(shell, item):
    middle = item.mapToScene(item.boundingRect().center()).toPoint()
    QTest.mouseClick(shell.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, middle)


def on(shell, app, title):  # noqa: F811
    assert spin(app, lambda: any(title in text for text in words(shell))), words(shell)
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
    on(dash, app, "What can I help you with, sam?")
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
    for title in ("What should Dash listen to?", "Pick your look", "Where answers appear", "Try one question"):
        press(dash, button(dash))
        on(dash, app, title)
    assert "What does return on investment mean?" in [one.property("title") for one in seen(dash, "ChoiceCard")]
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
    assert dash.settings.get("app.welcomed") is True
    assert dash.settings.get("notes.name") == "" == dash.settings.get("profile.uses")
    assert any(text.startswith("Good ") and "," not in text for text in words(dash))


@pytest.mark.parametrize("step", range(8))
def test_nothing_is_cut_in_the_smallest_window(open_dash, app, step):  # noqa: F811
    dash = open_dash({"app.welcome_step": step, "audio.download_paused": True, "notes.name": "Bartholomew-Alexander", "profile.uses": "interviews,meetings"})
    dash.window.resize(780, 580)
    spin(app, lambda: False, 1.0)
    # The first line of the page stands under the mascot, and the button to go on is there.
    title = max((one for one in seen(dash, "Txt") if one.property("kind") == "display"), key=lambda one: one.width())
    guide = min((one for one in seen(dash, "Puff") if one.property("size") > 45), key=high)
    assert high(title) >= high(guide) + guide.height() - 6
    assert high(button(dash)) + button(dash).height() < 580
    for card in seen(dash, "ChoiceCard"):
        text = [one for one in everything(card) if one.metaObject().className().startswith("Txt_") and one.isVisible()]
        assert not [one.property("text") for one in text if one.property("truncated")]


def test_every_service_can_be_chosen(open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 3, "audio.download_paused": True})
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
