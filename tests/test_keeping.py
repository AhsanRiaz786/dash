"""Nothing that a person wrote, said or chose is lost, and nothing private is kept by surprise."""

import sqlite3
import time

from PySide6.QtCore import QObject
from PySide6.QtQml import QQmlExpression

from dash_app.core import keys, paths
from test_interface import app, open_dash, spin  # noqa: F401
from test_recover import READY


def test_the_history_shows_what_was_asked_for_at_the_moment_it_changes(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    for number in range(40):
        dash.history.add("typed" if number % 2 else "voice", f"Question {number} about Élan", "Yes.", "groq", 1.0)
    seen = []
    dash.past.refresh()
    page = QQmlExpression(dash.engine.rootContext(), dash.window, "Past.items.length")
    page.setNotifyOnValueChanged(True)
    page.evaluate()
    # The page reads the list at the moment of the signal, before any other listener hears of it.
    page.valueChanged.connect(lambda: seen.append(page.evaluate()[0]))
    dash.past.filter("question 17", "", False)
    assert seen[-1:] == [1]
    dash.past.filter("elan", "voice", False)
    assert seen[-1] == 20
    dash.past.filter(" ".join(f"word{n}" for n in range(1200)), "", False)
    assert seen[-1] == 0 and not dash.past.stuck


def test_everything_deleted_in_a_row_comes_back_together(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    ids = [dash.history.add("typed", f"Question {n}", "Yes.", "groq", 1.0) for n in range(5)]
    dash.past.refresh()
    for ident in ids:
        dash.past.remove(ident)
    assert spin(app, lambda: len(dash.past._gone) == 5) and not dash.past.items
    toasts = [one for one in dash.window.findChildren(QObject) if one.metaObject().className().startswith("Toasts")]
    QQmlExpression(dash.engine.rootContext(), toasts[0], "jobs[count]()").evaluate()
    assert spin(app, lambda: len(dash.past.items) == 5)


def test_deleting_from_a_busy_file_does_not_hold_up_the_window(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    ident = dash.history.add("typed", "Kept", "Yes.", "groq", 1.0)
    holder = sqlite3.connect(paths.database_file())
    holder.execute("BEGIN EXCLUSIVE")
    said_so = []
    dash.past.failed.connect(said_so.append)
    began = time.monotonic()
    dash.past.remove(ident)
    assert time.monotonic() - began < 0.2
    assert spin(app, lambda: said_so)
    holder.close()
    assert spin(app, lambda: [one["question"] for one in dash.past.items] == ["Kept"], 12)


def test_reset_keeps_what_may_be_kept_and_sent(open_dash, app):  # noqa: F811
    chosen = {"history.save": False, "documents.use": False, "memory.resume": False, "memory.turns": 0}
    dash = open_dash({**READY, **chosen})
    dash.settings.reset()
    assert {key: dash.settings.get(key) for key in chosen} == chosen


def test_a_typed_question_stands_in_the_history_as_it_was_typed(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)

    def ask(work):
        before = dash.live.count
        work()
        assert spin(app, lambda: dash.live.count > before and dash.live.turn["status"] == "done")

    dash.settings.set("history.save", False)
    ask(lambda: dash.live.ask("What is a private matter?"))
    dash.settings.set("history.save", True)
    ask(lambda: dash.live.refine("Make it shorter"))
    ask(lambda: dash.live.ask("What is TCP?"))
    ask(lambda: dash.live.refine("Give an example"))
    titles = [entry.question for entry in dash.history.find()]
    assert titles[2:] == ["Make it shorter"] and titles[1] == "What is TCP?"
    assert titles[0].startswith("Give an example: ")


def test_a_question_that_was_not_sent_waits_in_its_box(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    dash.live.write("Half a questi")
    assert dash.live.draft == "Half a questi"


def test_a_deleted_answer_never_gives_its_number_away(private_home):
    from dash_app.engine.history import History
    history = History()
    first = history.add("typed", "One", "1", "groq", 1.0)
    gone = history.remove(first)
    second = history.add("typed", "Two", "2", "groq", 1.0)
    history.restore(gone)
    history.restore(gone)
    assert second != first and [one.question for one in history.find()] == ["Two", "One"]
