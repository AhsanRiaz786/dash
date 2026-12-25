"""Open the database, and set damaged files aside instead of refusing to start."""

from __future__ import annotations

import os
import sqlite3
import time
from pathlib import Path
from typing import List

from dash_app.core import log

_log = log.get("store")
damaged: List[str] = []  # what could not be read since Dash was opened, in plain words


def set_aside(file: Path, what: str) -> None:
    """Rename a damaged file. Nothing is deleted, so it can still be rescued."""
    kept = file.with_name(f"{file.stem}-damaged-{time.strftime('%Y%m%d-%H%M%S')}{file.suffix}")
    try:
        os.replace(file, kept)
        _log.warning("Set a damaged file aside: %s", kept.name)
    except OSError as error:
        _log.warning("A damaged file could not be moved: %s", type(error).__name__)
    damaged.append(what)


def drop_damaged(folder: Path) -> int:
    """Delete the copies that were set aside. Returns how many there were."""
    kept = [file for file in folder.glob("*-damaged-*") if file.is_file()]
    for file in kept:
        file.unlink(missing_ok=True)
    damaged.clear()
    return len(kept)


def open_database(file: Path, schema: str) -> sqlite3.Connection:
    """A working database, new if the old one cannot be read."""
    for last in (False, True):
        database = sqlite3.connect(file, check_same_thread=False, timeout=10)
        try:
            database.execute("PRAGMA foreign_keys=ON")
            database.execute("PRAGMA secure_delete=ON")  # what is deleted is also wiped from the file
            if database.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
                raise sqlite3.DatabaseError("The database is damaged")
            database.executescript(schema)
            return database
        except sqlite3.OperationalError:  # busy or read-only: not damaged
            database.close()
            raise
        except sqlite3.DatabaseError:
            database.close()
            if last:
                raise
            set_aside(file, "history and documents")
    raise AssertionError("unreachable")
