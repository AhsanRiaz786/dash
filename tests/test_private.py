"""Who gets a question, and what goes along with it."""

import threading

import mock_provider
import pytest

from dash_app.core import keys, paths
from dash_app.engine.history import History, Memory
from dash_app.engine.library import Library
from dash_app.engine.session import Session

@pytest.fixture
def talk(settings):
    """A conversation that waits for each answer. Gives the problem, if there was one."""
    done, heard = threading.Event(), []

    def emit(name, value):
        if name in ("answered", "failed"):
            heard.append((name, value))
            done.set()

    settings.update({"ollama.model": "mock-small", "documents.use": False})
    session = Session(settings, Library(None), History(), None, emit)

    def ask(text, **more):
        done.clear()
        session.ask(text, source="typed", **more)
        assert done.wait(8)
        name, value = heard[-1]
        return value["problem"] if name == "failed" else None

    ask.session = session
    return ask


def sent():
    return str(mock_provider.Handler.requests[-1]["body"])


def test_what_stayed_at_home_is_never_sent_to_a_company_later(talk, settings):
    keys.put("groq", "mock-good-key")
    settings.set("provider", "ollama")
    assert talk("My private salary question") is None
    assert talk("And next year?") is None and "private salary" in sent()  # at home everything goes along
    settings.set("provider", "groq")
    assert talk("What is a queue?") is None and "private salary" not in sent()
    again = Memory(5, 3)  # the same after a restart
    again.resume(talk.session.history, 120)
    assert "private salary" not in str(again.messages()) and "private salary" in str(again.messages(own=True))
    settings.set("provider", "ollama")
    assert talk("And a stack?") is None and "private salary" in sent()


def test_a_private_picture_stays_as_well():
    memory = Memory(5, 3)
    memory.add_image("image/png", "PRIVATE", "A payslip.", own=True)
    memory.add_image("image/png", "PUBLIC", "A chart.")
    assert "PRIVATE" not in str(memory.messages(images=True)) and "PUBLIC" in str(memory.messages(images=True))
    assert "PRIVATE" in str(memory.messages(images=True, own=True))


def test_a_follow_up_on_a_private_answer_is_not_sent_but_explained(talk, settings):
    keys.put("groq", "mock-good-key")
    before = len(mock_provider.Handler.requests)
    problem = talk("Make it shorter", after=("My private question", "A private answer"), stayed=True)
    assert problem.kind == "private" and len(mock_provider.Handler.requests) == before


def test_answers_from_before_this_was_noted_count_as_private(tmp_path):
    import sqlite3
    old = sqlite3.connect(tmp_path / "dash.db")
    old.execute("CREATE TABLE answers(id INTEGER PRIMARY KEY, asked REAL, source TEXT, question TEXT, "
                "answer TEXT, provider TEXT, seconds REAL, saved INTEGER DEFAULT 0)")
    old.execute("INSERT INTO answers VALUES(1, 1, 'typed', 'Old', 'Yes.', 'ollama', 1, 0)")
    old.commit()
    old.close()
    history = History(tmp_path / "dash.db")
    history.add("typed", "New", "Yes.", "groq", 1.0)
    assert [(entry.question, entry.own) for entry in history.find()] == [("New", False), ("Old", True)]


def test_the_database_keeps_the_note(talk, settings):
    settings.set("provider", "ollama")
    assert talk("Kept at home?") is None
    talk.session.history.close()
    assert History(paths.database_file()).find()[0].own is True
