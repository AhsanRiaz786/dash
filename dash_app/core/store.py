"""Open the database, and set damaged files aside instead of refusing to start."""

from __future__ import annotations

import os
import sqlite3
import time
import unicodedata
from pathlib import Path
from typing import Callable, List

from dash_app.core import log

_log = log.get("store")
damaged: List[str] = []  # what could not be read since Dash was opened, in plain words
closed: List[str] = []   # what is fine, but cannot be written to right now


def set_aside(file: Path, what: str) -> None:
    """Rename a damaged file. Nothing is deleted, so it can still be rescued."""
    kept = file.with_name(f"{file.stem}-damaged-{time.strftime('%Y%m%d-%H%M%S')}{file.suffix}")
    try:
        os.replace(file, kept)
        _log.warning("Set a damaged file aside: %s", kept.name)
    except OSError as error:
        _log.warning("A damaged file could not be moved: %s", type(error).__name__)
    damaged.append(what)


def drop_damaged(folder: Path, what: str = "") -> None:
    """Delete the copies that were set aside, or only those of one file. Raises when one stays."""
    held = None
    for file in folder.glob(f"{what}*-damaged-*"):
        try:
            file.unlink(missing_ok=True)
        except OSError as error:
            held = error
    if held:
        raise held
    damaged.clear()


def fold(text: str) -> str:
    """Small letters without accents, so that "elan" finds "Élan"."""
    return "".join(one for one in unicodedata.normalize("NFKD", text or "").casefold()
                   if not unicodedata.combining(one))


def _open(file: "Path | str", schema: str) -> sqlite3.Connection:
    database = sqlite3.connect(file, check_same_thread=False, timeout=1)
    database.text_factory = lambda raw: raw.decode("utf-8", "replace")  # a damaged letter is no reason to stop
    database.create_function("fold", 1, fold, deterministic=True)
    try:
        database.execute("PRAGMA foreign_keys=ON")
        database.execute("PRAGMA secure_delete=ON")  # what is deleted is also wiped from the file
        if database.execute("PRAGMA quick_check(1)").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("The database is damaged")
        database.executescript(schema)
        database.execute("PRAGMA user_version=1")  # fails now rather than later if nothing can be written
        return database
    except sqlite3.Error:
        database.close()
        raise


# Busy, locked, not allowed, read-only, disk fault, full, and out of reach.
_FINE = {3, 5, 6, 8, 10, 13, 14}


def _in_use(error: sqlite3.Error) -> bool:
    """Something is in the way, but the file itself is fine."""
    return (getattr(error, "sqlite_errorcode", None) or 0) & 0xFF in _FINE


def open_database(file: Path, schema: str) -> sqlite3.Connection:
    """A working database: a new one if the old cannot be read, one in memory if it cannot be written."""
    if _emptied(file):
        set_aside(file, "history and documents")
    try:
        return _open(file, schema)
    except sqlite3.DatabaseError as error:
        if _in_use(error):
            _log.warning("The database cannot be written to: %s", error)
            if "history and documents" not in closed:
                closed.append("history and documents")
            return _open(":memory:", schema)
    set_aside(file, "history and documents")
    return _open(file if not file.exists() else ":memory:", schema)


def _emptied(file: Path) -> bool:
    """Something cut the file off. Dash never leaves one without content, except in the middle of a change."""
    try:
        return file.stat().st_size == 0 and not file.with_name(f"{file.name}-journal").exists()
    except OSError:
        return False


def in_memory(database: sqlite3.Connection) -> bool:
    """A stand-in, because the file could not be written to."""
    return not database.execute("PRAGMA database_list").fetchone()[2]


def reopen(file: Path, schema: str) -> sqlite3.Connection:
    """The file itself. Waits up to a second and raises while it still cannot be written to."""
    return _open(file, schema)


def move(database: sqlite3.Connection, real: sqlite3.Connection,
         carry: Callable[[sqlite3.Connection], None]) -> sqlite3.Connection:
    """Leave the stand-in in memory for the file, with what `carry` puts into it."""
    try:
        with real:
            carry(real)
    except BaseException:
        real.close()
        raise
    database.close()
    return real


def back_to_file(database: sqlite3.Connection, file: Path, schema: str) -> sqlite3.Connection:
    """The file itself instead of a stand-in in memory. Raises while it still cannot be written to."""
    if not in_memory(database):
        return database
    real = _open(file, schema)
    database.close()
    return real
