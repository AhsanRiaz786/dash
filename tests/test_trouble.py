"""When something is in the way: locked and damaged files, lost devices, keys that stay."""

import json
import sqlite3
import threading
import time
import zipfile

import numpy as np
import pytest

from dash_app.core import keys, paths, spec, store
from dash_app.core.settings import Settings, Unreadable
from dash_app.engine import answers, documents, errors, providers, sources
from dash_app.engine import session as session_module
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.providers import Message, Request
from dash_app.engine.session import Session


@pytest.fixture(autouse=True)
def clean_lists():
    store.damaged.clear()
    store.closed.clear()
    yield
    store.damaged.clear()
    store.closed.clear()


# -- files ------------------------------------------------------------------------------


def test_a_database_that_was_cut_off_is_set_aside_and_a_new_one_works():
    history = History()
    for number in range(400):
        history.add("typed", f"Question {number}", "word " * 60, "groq", 1.0)
    history.close()
    file = paths.database_file()
    file.write_bytes(file.read_bytes()[:int(file.stat().st_size * 0.9)])
    again = History()
    assert store.damaged and not store.closed
    again.add("typed", "Kept", "Yes.", "groq", 1.0)
    again.close()
    assert [entry.question for entry in History().find()] == ["Kept"]


def test_a_busy_database_is_not_mistaken_for_a_damaged_one():
    History().close()
    holder = sqlite3.connect(paths.database_file())
    holder.execute("BEGIN EXCLUSIVE")
    History().close()
    holder.close()
    assert store.closed and not store.damaged and paths.database_file().exists()


def test_a_settings_file_in_use_is_waited_for_and_never_replaced(monkeypatch):
    Settings().set("profile.about", "A cook.")
    before, tries = paths.settings_file().read_text(encoding="utf-8"), []
    read = type(paths.settings_file()).read_text

    def busy(self, *args, **more):
        if self.name == "settings.json" and len(tries) < busy.times:
            tries.append(1)
            raise PermissionError("in use")
        return read(self, *args, **more)

    monkeypatch.setattr(type(paths.settings_file()), "read_text", busy)
    monkeypatch.setattr("dash_app.core.settings.time.sleep", lambda _s: None)
    busy.times = 3
    assert Settings().get("profile.about") == "A cook."
    tries.clear()
    busy.times = 99
    with pytest.raises(Unreadable):
        Settings()
    busy.times = 0
    assert paths.settings_file().read_text(encoding="utf-8") == before and not store.damaged


def test_a_setting_that_cannot_be_saved_still_counts_and_is_saved_later(monkeypatch):
    values, told, heard = Settings(), [], []
    values.on_unsaved = lambda: told.append(1)
    values.on_change(lambda key, value: heard.append((key, value)))
    write = values._write

    def refuse():
        raise PermissionError("read-only")

    values._write = refuse
    values.set("history.save", False)
    values.set("overlay.seconds", 20)
    assert values.get("history.save") is False and heard[0] == ("history.save", False)
    assert told == [1] and values.unsaved
    values._write = write
    values.flush()
    assert not values.unsaved
    assert json.loads(paths.settings_file().read_text(encoding="utf-8"))["history.save"] is False


# -- keys -------------------------------------------------------------------------------


def test_a_key_that_stays_is_never_called_removed(monkeypatch):
    keys.put("groq", "mock-good-key")
    store_ = keys.keyring.get_keyring()

    def refuse(_service, _name):
        raise keys.PasswordDeleteError("not allowed")

    monkeypatch.setattr(store_, "delete_password", refuse)
    with pytest.raises(keys.KeyStoreError) as error:
        keys.remove("groq")
    assert error.value.message and error.value.fix
    keys.remove("gemini")  # nothing was stored, so nothing is wrong
