"""The notes of past meetings, in the same file as the history."""

from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from dash_app.core import paths, store

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meetings(
  id INTEGER PRIMARY KEY AUTOINCREMENT, began REAL, lasted REAL, state TEXT, title TEXT, notes TEXT, own INTEGER DEFAULT 0);
"""
_COLUMNS = "id, began, lasted, state, title, notes, own"
HEARD, WRITTEN = "heard", "written"   # only what was said, or finished notes


@dataclass(frozen=True)
class Meeting:
    id: int
    began: float
    lasted: float
    state: str
    title: str
    notes: Dict[str, Any]   # for one that is only heard: its lines
    own: bool = False       # only a machine of the person's own has seen it


class Meetings:
    def __init__(self, file: Optional[Path] = None) -> None:
        self._lock = threading.RLock()
        self._file = file or paths.database_file()
        self._db = store.open_database(self._file, _SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def rejoin(self) -> bool:
        """Move meetings from memory into the file. Raises while the file is still busy."""
        if not store.in_memory(self._db):
            return False
        real = store.reopen(self._file, _SCHEMA)
        with self._lock:
            def carry(real: sqlite3.Connection) -> None:
                names = _COLUMNS.partition(", ")[2]
                real.executemany(f"INSERT INTO meetings({names}) VALUES(?,?,?,?,?,?)",
                                 self._db.execute(f"SELECT {names} FROM meetings ORDER BY id").fetchall())

            self._db = store.move(self._db, real, carry)
            return True

    def begin(self, began: float) -> int:
        with self._lock, self._db:
            return self._db.execute("INSERT INTO meetings(began, lasted, state, title, notes) VALUES(?,0,?,'','{}')",
                                    (began, HEARD)).lastrowid

    def keep(self, ident: int, state: str, notes: Dict[str, Any], *, lasted: Optional[float] = None,
             title: str = "", own: bool = False) -> bool:
        """False when the meeting was deleted in the meantime."""
        with self._lock, self._db:
            return self._db.execute(
                "UPDATE meetings SET state=?, notes=?, title=?, own=?, lasted=coalesce(?, lasted) WHERE id=?",
                (state, json.dumps(notes, ensure_ascii=False), title, int(own), lasted, ident)).rowcount > 0

    def list(self) -> List[Meeting]:
        """Newest first."""
        with self._lock:
            rows = self._db.execute(f"SELECT {_COLUMNS} FROM meetings ORDER BY began DESC, id DESC").fetchall()
        return [Meeting(*row[:5], json.loads(row[5]), bool(row[6])) for row in rows]

    def get(self, ident: int) -> Optional[Meeting]:
        return next((one for one in self.list() if one.id == ident), None)

    def done(self, ident: int, number: int, done: bool) -> None:
        """Tick a task off, or put it back."""
        with self._lock:
            one = self.get(ident)
            if one and one.state == WRITTEN and 0 <= number < len(one.notes["tasks"]):
                one.notes["tasks"][number]["done"] = done
                self.keep(ident, WRITTEN, one.notes, title=one.title, own=one.own)

    def remove(self, ident: int) -> None:
        with self._lock, self._db:
            self._db.execute("DELETE FROM meetings WHERE id=?", (ident,))

    def clear(self) -> None:
        """Raises when the file still holds something."""
        with self._lock:
            self._db = store.back_to_file(self._db, self._file, _SCHEMA)
        with self._lock, self._db:
            self._db.execute("DELETE FROM meetings")
        with self._lock:
            self._db.execute("VACUUM")  # so deleted text does not linger in the file

    def facts(self, own: bool) -> List[tuple]:
        """What was agreed, for questions about it: the text and the name of the meeting.

        A meeting that only a machine of the person's own has seen stays with those."""
        out = []
        for one in self.list():
            if one.state != WRITTEN or one.own and not own:
                continue
            for kind, name in (("decisions", "Decided"), ("tasks", "Task"), ("open", "Still open")):
                out += [(f"{name}: {item['text']}" + (f" ({'me' if item['mine'] else item['who']})" if item.get("who") or item.get("mine") else "")
                         + (f", {item['due']}" if item.get("due") else ""), one.title, one.began)
                        for item in one.notes[kind] if item["sure"]]
        return out
