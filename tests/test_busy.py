"""Files that another program holds for a while. Nothing may get lost or go unsaid."""

import json
import sqlite3

import numpy as np
import pytest

from dash_app.core import paths, store
from dash_app.engine import practice
from dash_app.engine.history import History
from dash_app.engine.library import Library


@pytest.fixture(autouse=True)
def clean_lists():
    store.damaged.clear()
    store.closed.clear()
    yield
    store.damaged.clear()
    store.closed.clear()


@pytest.fixture
def holder():
    """Another program that has the database for itself."""
    History().add("typed", "Before", "Yes.", "groq", 1.0)
    held = sqlite3.connect(paths.database_file())
    held.execute("BEGIN EXCLUSIVE")
    yield held
    held.close()


class Reader:
    """Stands in for the search model."""

    def sentences(self, texts):
        return np.ones((len(texts), 4), dtype=np.float32) / 2

    def sentence(self, _text):
        return self.sentences([""])[0]


def words(folder, name, text="A long line about shops and stock. "):
    file = folder / name
    file.write_text(text * 40, encoding="utf-8")
    return file


def test_answers_written_meanwhile_join_the_file(holder):
    history = History()
    history.add("typed", "Meanwhile", "Yes.", "ollama", 1.0, own=True)
    with pytest.raises(sqlite3.Error):
        history.rejoin()
    assert [entry.question for entry in history.find()] == ["Meanwhile"]
    holder.close()
    assert history.rejoin() and not history.rejoin()
    assert [(entry.question, entry.own) for entry in history.find()] == [("Meanwhile", True), ("Before", False)]
    assert [entry.question for entry in History().find()] == ["Meanwhile", "Before"]


def test_documents_added_meanwhile_join_the_file_or_leave_nothing_behind(holder, tmp_path):
    for joins in (False, True):
        library = Library(Reader())
        library.add(words(tmp_path, f"{joins}.txt", f"Shop number {joins} sells bread and tea. "))
        if joins:
            holder.close()
            assert library.rejoin() and library.search("bread", 3)
        library.close()
        assert len(list(paths.documents_dir().iterdir())) == int(joins)
    assert [entry.name for entry in Library(Reader()).list()] == ["True.txt"]


def test_a_copy_that_is_open_elsewhere_stays_in_the_list(tmp_path, monkeypatch):
    library = Library(Reader())
    for name in ("one", "two", "three"):
        library.add(words(tmp_path, f"{name}.txt", f"The {name} shop sells bread and tea. "))
    held = library.list()[1].id
    unlink = type(tmp_path).unlink

    def busy(self, *args, **more):
        if self.stem == held:
            raise PermissionError("in use")
        return unlink(self, *args, **more)

    with monkeypatch.context() as patch:
        patch.setattr(type(tmp_path), "unlink", busy)
        with pytest.raises(OSError):
            library.remove(held)
        assert len(library.list()) == 3
        with pytest.raises(OSError):
            library.clear()
        assert [entry.id for entry in library.list()] == [held]
    library.remove(held)
    assert library.list() == [] and not list(paths.documents_dir().iterdir())


def test_own_questions_that_are_busy_are_never_replaced(monkeypatch):
    practice.Own().add(practice.read_questions("What makes a good soup?\nWhat makes a good stew?"))
    read = type(paths.own_questions_file()).read_text

    def busy(self, *_args, **_more):
        raise PermissionError("in use")

    with monkeypatch.context() as patch:
        patch.setattr(type(paths.own_questions_file()), "read_text", busy)
        own = practice.Own()
        assert own.unread and own.questions == []
        assert own.add(practice.read_questions("What makes a good pie?")) == 1 and own.unsaved
        assert own.mend() is False
    assert len(json.loads(read(paths.own_questions_file(), encoding="utf-8"))) == 2
    assert own.mend() and len(own.questions) == 3 == len(practice.Own().questions)


def test_an_emptied_database_is_reported():
    History().add("typed", "Kept?", "Yes.", "groq", 1.0)
    paths.database_file().write_bytes(b"")
    assert History().find() == [] and store.damaged
