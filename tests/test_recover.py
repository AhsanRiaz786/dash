"""The open window, while a file, a folder or a microphone is not there."""

import sqlite3
import threading
import time

import shiboken6
from PySide6.QtCore import QEvent, QObject
from test_interface import app, open_dash, shown, spin  # noqa: F401  the same window for every test

from dash_app.core import keys, paths, store
from dash_app.engine.history import History

READY = {"app.welcomed": True, "app.seen_edition": "meetings"}


def said(dash):
    heard = []
    dash.desk.notice.connect(lambda text, _icon: heard.append(text))
    return heard


def test_a_busy_history_comes_back_while_dash_is_open(open_dash, app):  # noqa: F811
    History().add("typed", "Before", "Yes.", "groq", 1.0)
    holder = sqlite3.connect(paths.database_file())
    holder.execute("BEGIN EXCLUSIVE")
    dash = open_dash(READY)
    heard = said(dash)
    dash.history.add("typed", "Meanwhile", "Yes.", "groq", 1.0)
    assert dash.desk.read_only and dash.past.stuck
    holder.close()
    assert spin(app, lambda: not store.closed, 12) and spin(app, lambda: heard)
    assert not dash.desk.read_only and not dash.past.stuck and "Nothing was lost" in heard[0]
    assert [one["question"] for one in dash.past.items] == ["Meanwhile", "Before"]
    assert len(History().find()) == 2


def test_undo_waits_for_a_busy_history(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    ident = dash.history.add("typed", "Kept", "Yes.", "groq", 1.0)
    dash.past.remove(ident)
    assert spin(app, lambda: ident in dash.past._gone)
    holder = sqlite3.connect(paths.database_file())
    holder.execute("BEGIN EXCLUSIVE")
    problems = []
    dash.past.failed.connect(problems.append)
    dash.past.undo(ident)
    assert spin(app, lambda: len(problems) == 1)
    holder.close()
    assert spin(app, lambda: [one["question"] for one in dash.past.items] == ["Kept"], 12)


def test_a_table_from_a_busy_history_says_so(open_dash, app, tmp_path, monkeypatch):  # noqa: F811
    from PySide6.QtCore import QUrl
    dash = open_dash(READY)
    monkeypatch.setattr(dash.history, "export", lambda _file: (_ for _ in ()).throw(sqlite3.OperationalError("busy")))
    assert dash.past.export(QUrl.fromLocalFile(str(tmp_path / "all.csv"))) == -2


def test_a_recording_survives_a_look_at_another_page(open_dash, app, monkeypatch):  # noqa: F811
    from dash_app.ui.bridge import coach as module
    dash = open_dash(READY)

    class Quiet:
        label, steady = "Mic", False
        start = stop = lambda *_: None

    monkeypatch.setattr("dash_app.engine.take.needed", lambda _model: ())
    monkeypatch.setattr(module.sources, "create", lambda *_: Quiet())
    finished = []
    monkeypatch.setattr(dash.coach, "_write_down", lambda: finished.append(1) or dash.coach._set("ready"))
    dash.show()
    dash.window.setProperty("page", "practice")
    spin(app, lambda: False, 0.6)
    dash.coach.record()
    assert spin(app, lambda: dash.coach.phase == "recording")
    dash.window.setProperty("page", "history")

    def written() -> bool:
        # Without animations the old page waits for the running loop to throw it away, and a test has none.
        for one in dash.window.findChildren(QObject):
            if shiboken6.isValid(one):
                app.sendPostedEvents(one, QEvent.Type.DeferredDelete)
        return finished == [1]

    assert spin(app, written)


def test_a_slow_microphone_does_not_hold_the_window(open_dash, app, monkeypatch):  # noqa: F811
    from dash_app.ui.bridge import coach as module
    dash, gate, closed = open_dash(READY), threading.Event(), []

    class Slow:
        label = "Mic"
        start = lambda self, _on: gate.wait(5)
        stop = lambda self: closed.append(1)

    monkeypatch.setattr("dash_app.engine.take.needed", lambda _model: ())
    monkeypatch.setattr(module.sources, "create", lambda *_: Slow())
    before = time.monotonic()
    dash.coach.record()
    assert time.monotonic() - before < 0.5 and dash.coach.phase == "opening"
    dash.coach.finish()  # the person looks elsewhere before it is open
    gate.set()
    assert spin(app, lambda: closed) and dash.coach.phase == "ready"


def test_a_file_that_waits_on_a_missing_folder_is_named(open_dash, app):  # noqa: F811
    paths.waiting_file().parent.mkdir(parents=True, exist_ok=True)
    paths.waiting_file().write_text('[["Z:/gone/notes.txt", "notes"]]', encoding="utf-8")
    before = time.monotonic()
    dash = open_dash(READY)
    assert time.monotonic() - before < 20  # a slow computer takes 8, a search for the folder half a minute
    assert dash.docs.waiting == ["notes.txt"]  # until the download that reading needs


def test_a_follow_up_at_a_company_leaves_a_private_answer_out(open_dash, app):  # noqa: F811
    import mock_provider
    keys.put("groq", "mock-good-key")
    dash = open_dash({**READY, "provider": "ollama", "ollama.model": "mock-small", "ollama.works": True})
    done = lambda number: spin(app, lambda: dash.live.turn and dash.live.turn["id"] == number
                               and dash.live.turn["status"] in ("done", "failed"))
    dash.live.ask("My private question")
    assert done(1) and dash.live.turn["own"]
    dash.settings.set("provider", "groq")
    asked = len(mock_provider.Handler.requests)
    dash.live.refine("Make it shorter")
    assert done(2) and dash.live.turn["status"] == "failed"
    assert dash.live.turn["problem"]["title"] == "That answer stayed on your own computer."
    assert len(mock_provider.Handler.requests) == asked
    dash.live.ask("And the next year?")
    assert done(3) and "My private question" not in str(mock_provider.Handler.requests[-1]["body"])


def test_an_answer_names_the_document_it_was_looked_up_in(open_dash, app, monkeypatch):  # noqa: F811
    from dash_app.ui.bridge.live import _names
    assert _names(["One.md", "Two.md"]) == "One.md and Two.md"
    assert _names(["One.md", "Two.md", "Three.md"]) == "One.md and 2 more files"
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)
    monkeypatch.setattr(dash.library, "find", lambda *_: [("Back within 30 days.", "Refund rules.docx")] * 2)
    dash.live.ask("How long do refunds take?")
    assert spin(app, lambda: dash.live.turn and dash.live.turn["status"] == "done")
    assert dash.live.turn["notes"] == "Refund rules.docx"
    seen = [one.property("file") for one in shown(dash, "Source")]
    assert "Refund rules.docx" in seen


def test_a_person_dash_knows_nothing_about_is_never_made_up(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash({**READY, "profile.about": ""})
    dash.live.ask("Tell me about yourself.")
    assert spin(app, lambda: dash.live.turn and dash.live.turn["status"] == "done")
    assert dash.live.turn["stranger"] and "[your current role]" in dash.live.turn["text"]
    dash.settings.set("profile.about", "Shop manager with a team of six.")
    dash.live.ask("Tell me about yourself.")
    assert spin(app, lambda: dash.live.turn and dash.live.turn["status"] == "done" and dash.live.count == 2)
    assert not dash.live.turn["stranger"]
