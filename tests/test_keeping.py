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
