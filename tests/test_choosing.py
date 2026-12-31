"""Adding a company, choosing a model, and the way out of a failed answer, on the screen."""

import pytest

from dash_app.core import keys
from dash_app.core.companies import COMPANIES
from dash_app.ui.bridge.desk import LINKS
from tests.test_interface import app, open_dash, spin  # noqa: F401

READY = {"app.welcomed": True, "app.seen_edition": "meetings"}


def test_every_company_has_a_page_for_keys_and_one_for_credit():
    for name, one in COMPANIES.items():
        assert LINKS[name] == one.page and LINKS[f"{name}.money"] == one.money


def every(item):
    yield item
    for child in item.childItems():
        yield from every(child)


def named(dash, name: str) -> list:
    return [one for one in every(dash.window.contentItem()) if one.isVisible()
            and name in (one.property("text"), one.property("title")) and one.metaObject().indexOfSignal("clicked()") + one.metaObject().indexOfSignal("picked()") > -2]


def test_a_company_is_added_from_its_tile_and_then_answers(open_dash, app, provider):  # noqa: F811
    from PySide6.QtCore import QMetaObject

    dash = open_dash({**READY, "deepseek.url": f"{provider}/at/deepseek/v1"})
    dash.window.setProperty("section", "accounts")
    dash.window.setProperty("page", "settings")
    assert spin(app, lambda: named(dash, "DeepSeek"))
    QMetaObject.invokeMethod(named(dash, "DeepSeek")[0], "picked")
    assert spin(app, lambda: named(dash, "Open the page") and named(dash, "Add credit"))
    dash.keys.check("deepseek", "mock-bad-key")
    assert spin(app, lambda: not dash.keys.testing) and not dash.keys.hints["deepseek"]
    dash.keys.check("deepseek", "mock-good-key")
    assert spin(app, lambda: named(dash, "Answer with DeepSeek"))
    assert dash.settings.get("deepseek.model") == "deepseek-flash"
    QMetaObject.invokeMethod(named(dash, "Answer with DeepSeek")[0], "clicked")
    assert dash.settings.get("provider") == "deepseek"
    dash.live.ask("What is a hash table?")
    assert spin(app, lambda: (dash.live.turn or {}).get("status") == "done") and dash.live.turn["provider"] == "DeepSeek"


@pytest.mark.parametrize("key, first, second", [
    ("mock-credit-key", "Switch model", "Add credit"), ("mock-daily-key", "Switch model", ""),
    ("mock-limit-key", "Ask again", "Switch model"), ("mock-bad-key", "Check the key", "Switch model"),
    ("mock-region-key", "Switch model", ""), ("mock-break-key", "Ask again", "Switch model")])
def test_a_failed_answer_shows_the_way_out(open_dash, app, key, first, second):  # noqa: F811
    keys.put("groq", key)
    dash = open_dash({**READY, "provider.fallback": False})
    dash.live.ask("What is a hash table?")
    assert spin(app, lambda: (dash.live.turn or {}).get("status") == "failed")
    assert spin(app, lambda: named(dash, first)), first
    assert not second or named(dash, second)


def test_choosing_another_model_asks_the_question_again(open_dash, app):  # noqa: F811
    from PySide6.QtCore import Q_ARG, QMetaObject

    keys.put("groq", "mock-credit-key")
    keys.put("gemini", "mock-good-key")
    dash = open_dash({**READY, "provider.fallback": False})
    dash.live.ask("What is a hash table?")
    assert spin(app, lambda: named(dash, "Switch model"))
    QMetaObject.invokeMethod(named(dash, "Switch model")[0], "clicked")

    def switcher():
        return next((one for one in every(dash.window.contentItem()) if one.metaObject().className().startswith("Switcher")), None)

    assert spin(app, lambda: switcher() and switcher().property("opened"))
    assert switcher().property("again") and not dash.window.property("switching")
    dash.keys.use("gemini")
    from PySide6.QtQuick import QQuickItem
    rows = next(one for one in every(dash.window.contentItem().parentItem() or dash.window.contentItem())
                if one.metaObject().indexOfMethod("take(QVariant)") >= 0 and isinstance(one, QQuickItem) and one.property("currentIndex") is not None)
    QMetaObject.invokeMethod(rows, "take", Q_ARG("QVariant", {"id": "gemini-3.8-flash"}))
    assert spin(app, lambda: (dash.live.turn or {}).get("status") == "done") and dash.live.turn["provider"] == "Gemini"
