"""Past questions and answers, and the short memory used for follow-ups."""

from __future__ import annotations

import csv
import re
import sqlite3
import threading
import time
from collections import deque
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Deque, List, Optional, Tuple

from dash_app.core import paths, store
from dash_app.engine.practice import readable
from dash_app.engine.providers import Message

_SCHEMA = """
CREATE TABLE IF NOT EXISTS answers(
  id INTEGER PRIMARY KEY, asked REAL, source TEXT, question TEXT, answer TEXT,
  provider TEXT, seconds REAL, saved INTEGER DEFAULT 0, own INTEGER DEFAULT 0, chat INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS answers_asked ON answers(asked);
CREATE TABLE IF NOT EXISTS chats(chat INTEGER PRIMARY KEY, name TEXT DEFAULT '', pinned INTEGER DEFAULT 0);
"""
_WORDS = 200  # more of them than this find the same, and the database has a limit
_COLUMNS = "id, asked, source, question, answer, provider, seconds, saved, own, chat"


def _complete(database: sqlite3.Connection) -> sqlite3.Connection:
    """Older files get the columns they lack. Nobody knows who saw those answers, so they count as private."""
    there = {column[1] for column in database.execute("PRAGMA table_info(answers)")}
    for name, value in (("own", 1), ("chat", 0)):
        if name not in there:
            with database:
                database.execute(f"ALTER TABLE answers ADD COLUMN {name} INTEGER DEFAULT {value}")
    return database


def new_chat() -> int:
    return int(time.time() * 1000)      # also different from those in another file


@dataclass(frozen=True)
class Entry:
    id: int
    asked: float
    source: str      # voice, typed, text, screen or practice
    question: str
    answer: str
    provider: str
    seconds: float
    saved: bool
    own: bool = False  # only a machine of the person's own has seen it
    chat: int = 0      # which conversation it belongs to, 0 when nobody knows
    name: str = ""       # of its conversation, only on the last answer that was removed from one
    pinned: bool = False

    @classmethod
    def of(cls, row: tuple) -> "Entry":
        return cls(*row[:7], bool(row[7]), bool(row[8]), row[9] or 0)


class History:
    def __init__(self, file: Optional[Path] = None) -> None:
        self._lock = threading.RLock()
        self._file = file or paths.database_file()
        self._db = _complete(store.open_database(self._file, _SCHEMA))
        self.wiped = 0  # how often everything was deleted
        self._last = 0  # the newest number given out, so that none is used twice

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def rejoin(self) -> bool:
        """Move answers from memory into the file. Raises while the file is still busy."""
        if not store.in_memory(self._db):
            return False
        real = store.reopen(self._file, _SCHEMA)
        with self._lock:
            def carry(real: sqlite3.Connection) -> None:
                _complete(real)
                names = _COLUMNS.partition(", ")[2]  # the file has numbers of its own
                rows = self._db.execute(f"SELECT {names} FROM answers ORDER BY id").fetchall()
                real.executemany(f"INSERT INTO answers({names}) VALUES(?,?,?,?,?,?,?,?,?)", rows)
                real.executemany("INSERT OR REPLACE INTO chats VALUES(?,?,?)", self._db.execute("SELECT chat, name, pinned FROM chats").fetchall())

            self._db = store.move(self._db, real, carry)
            return True

    def add(self, source: str, question: str, answer: str, provider: str, seconds: float,
            wiped: Optional[int] = None, own: bool = False, chat: int = 0) -> int:
        """`wiped` is the count when the question was asked. What was deleted since stays away."""
        with self._lock, self._db:
            if wiped is not None and wiped != self.wiped:
                return 0
            self._last = self._next()
            self._db.execute(
                "INSERT INTO answers(id, asked, source, question, answer, provider, seconds, own, chat) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                (self._last, time.time(), source, question, answer, provider, seconds, int(own), chat))
            return self._last

    def _next(self) -> int:
        return max(self._last, self._db.execute("SELECT max(id) FROM answers").fetchone()[0] or 0) + 1

    def complete(self, ident: int, before: str, answer: str, provider: str, seconds: float) -> None:
        """Put the finished text in place of `before`. An answer that was deleted since stays away."""
        with self._lock, self._db:
            self._db.execute("UPDATE answers SET answer=?, provider=?, seconds=? WHERE id=? AND answer=?",
                             (answer, provider, seconds, ident, before))

    def find(self, words: str = "", source: str = "", saved: bool = False,
             limit: int = 200) -> List[Entry]:
        """Newest first, optionally filtered."""
        where, values = ["1=1"], []
        for word in list(dict.fromkeys(store.fold(words).split()))[:_WORDS]:
            where.append("(instr(fold(question), ?) OR instr(fold(answer), ?))")
            values += [word] * 2
        if source:
            # Typed and selected text are one group to the person looking for them.
            group = ["text", "typed"] if source == "text" else [source]
            where.append(f"source IN ({', '.join('?' * len(group))})")
            values.extend(group)
        if saved:
            where.append("saved = 1")
        with self._lock:
            rows = self._db.execute(
                f"SELECT {_COLUMNS} FROM answers WHERE {' AND '.join(where)} "
                "ORDER BY asked DESC, id DESC LIMIT ?", (*values, limit)).fetchall()
        return [Entry.of(row) for row in rows]

    def attempts(self, question: str, limit: int = 3) -> List[Entry]:
        """What was answered to this practice question before, newest first."""
        with self._lock:
            rows = self._db.execute(
                f"SELECT {_COLUMNS} FROM answers WHERE source='practice' AND question=? "
                "ORDER BY asked DESC, id DESC LIMIT ?", (question, limit)).fetchall()
        return [Entry.of(row) for row in rows]

    def conversation(self, ident: int) -> List[Entry]:
        """The whole conversation that an answer belongs to, oldest first."""
        with self._lock:
            row = self._db.execute(f"SELECT {_COLUMNS} FROM answers WHERE id=?", (ident,)).fetchone()
            if not row:
                return []
            rows = self._db.execute(f"SELECT {_COLUMNS} FROM answers WHERE chat=? AND source<>'practice' ORDER BY asked, id",
                                    (row[9],)).fetchall() if row[9] else [row]
        return [Entry.of(one) for one in rows]

    def chats(self, limit: int = 60) -> List[Tuple[int, int, str, float, int]]:
        """Every conversation with its newest answer, its name or first question, when it was last used, and
        whether it is pinned. The pinned ones come first, then the newest."""
        with self._lock:
            return self._db.execute(
                "SELECT c.chat, newest, COALESCE(NULLIF(n.name, ''), (SELECT question FROM answers WHERE id=oldest)), used, "
                "COALESCE(n.pinned, 0) AS pin FROM (SELECT chat, MAX(id) AS newest, MIN(id) AS oldest, MAX(asked) AS used "
                "FROM answers WHERE source<>'practice' GROUP BY CASE WHEN chat THEN chat ELSE -id END) c "
                "LEFT JOIN chats n ON n.chat=c.chat AND c.chat<>0 ORDER BY pin DESC, used DESC, newest DESC LIMIT ?", (limit,)).fetchall()

    def label(self, ident: int, name: Optional[str] = None, pinned: Optional[bool] = None) -> int:
        """Name or pin the conversation of an answer. Returns its number, 0 when the answer is gone."""
        with self._lock, self._db:
            row = self._db.execute("SELECT chat FROM answers WHERE id=?", (ident,)).fetchone()
            if not row:
                return 0
            chat = row[0] or new_chat()
            if not row[0]:
                self._db.execute("UPDATE answers SET chat=? WHERE id=?", (chat, ident))
            self._db.execute("INSERT OR IGNORE INTO chats(chat) VALUES(?)", (chat,))
            if name is not None:
                self._db.execute("UPDATE chats SET name=? WHERE chat=?", (" ".join(name.split())[:120], chat))
            if pinned is not None:
                self._db.execute("UPDATE chats SET pinned=? WHERE chat=?", (int(pinned), chat))
            return chat

    def join(self, ident: int, chat: int) -> None:
        """An answer from before there were conversations becomes the start of one."""
        with self._lock, self._db:
            self._db.execute("UPDATE answers SET chat=? WHERE id=?", (chat, ident))

    def between(self, begin: float, end: float) -> List[Entry]:
        """What was answered in this time, oldest first."""
        with self._lock:
            rows = self._db.execute(f"SELECT {_COLUMNS} FROM answers WHERE asked BETWEEN ? AND ? AND source<>'practice' "
                                    "ORDER BY asked, id", (begin, end)).fetchall()
        return [Entry.of(one) for one in rows]

    def set_saved(self, ident: int, saved: bool) -> None:
        with self._lock, self._db:
            self._db.execute("UPDATE answers SET saved=? WHERE id=?", (int(saved), ident))

    def remove(self, ident: int) -> Optional[Entry]:
        """Returns what was removed, so it can be put back."""
        with self._lock, self._db:
            row = self._db.execute(f"SELECT {_COLUMNS} FROM answers WHERE id=?", (ident,)).fetchone()
            self._db.execute("DELETE FROM answers WHERE id=?", (ident,))
            entry = Entry.of(row) if row else None
            # The name of a conversation goes with its last answer.
            if entry and entry.chat and not self._db.execute("SELECT 1 FROM answers WHERE chat=?", (entry.chat,)).fetchone():
                told = self._db.execute("SELECT name, pinned FROM chats WHERE chat=?", (entry.chat,)).fetchone()
                self._db.execute("DELETE FROM chats WHERE chat=?", (entry.chat,))
                entry = replace(entry, name=told[0], pinned=bool(told[1])) if told else entry
        return entry

    def restore(self, entry: Entry) -> None:
        with self._lock, self._db:
            there = self._db.execute("SELECT asked FROM answers WHERE id=?", (entry.id,)).fetchone()
            if there and there[0] == entry.asked:
                return
            self._db.execute(f"INSERT INTO answers({_COLUMNS}) VALUES(?,?,?,?,?,?,?,?,?,?)", (
                self._next() if there else entry.id, entry.asked, entry.source, entry.question, entry.answer, entry.provider,
                entry.seconds, int(entry.saved), int(entry.own), entry.chat))
            if entry.name or entry.pinned:
                self._db.execute("INSERT OR IGNORE INTO chats VALUES(?,?,?)", (entry.chat, entry.name, int(entry.pinned)))

    def clear(self) -> None:
        """Raises when the file still holds something."""
        with self._lock:
            self.wiped += 1
            self._db = _complete(store.back_to_file(self._db, self._file, _SCHEMA))
        with self._lock, self._db:
            self._db.execute("DELETE FROM answers")
            self._db.execute("DELETE FROM chats")
        with self._lock:
            self._db.execute("VACUUM")  # so deleted text does not linger in the file

    def export(self, target: Path) -> int:
        """Write everything to a CSV file that opens cleanly in a spreadsheet."""
        entries = self.find(limit=1_000_000)
        with open(target, "w", newline="", encoding="utf-8-sig") as out:
            writer = csv.writer(out)
            writer.writerow(["When", "How it was asked", "Question", "Answer", "Provider"])
            for entry in entries:
                when = time.strftime("%Y-%m-%d %H:%M", time.localtime(entry.asked))
                answer = readable(entry.answer) if entry.source == "practice" else entry.answer
                answer = _BOLD.sub(r"\1", answer)  # a table has no bold
                writer.writerow([_plain(cell) for cell in (
                    when, _SAID.get(entry.source, entry.source), entry.question, answer,
                    entry.provider)])
        return len(entries)


# The words that the History page uses.
_SAID = {"voice": "Heard", "typed": "Typed", "text": "Selected text", "screen": "Screen",
         "practice": "Practice"}
# Marks around whole words only, so that a**2 in code stays as it is.
_BOLD = re.compile(r"(?<![\w*])\*\*(\S(?:.*?\S)?)\*\*(?![\w*])")


def _plain(cell: str) -> str:
    """Stop a spreadsheet from running text that starts like a formula.

    Some split at semicolons instead of commas, so every place counts where a cell could begin."""
    return _FORMULA.sub(r"\1'\2", _LISTED.sub(r"\1• ", cell))


_LISTED = re.compile(r"(^|[\r\n]\s*)[-+] (?=\S)")
# Quotes and letters nobody sees do not count, because a table program drops them.
_FORMULA = re.compile(r"((?:^|[;\t\r\n|])[\s\"'\u200b-\u200f\u2060\ufeff]*)([=+\-@])")


_TURN, _ALL = 4_000, 16_000  # characters of one text, and of everything that goes along


def _short(text: str) -> str:
    return text if len(text) <= _TURN else text[:_TURN].rstrip() + " …"


class Memory:
    """The last few turns, so "how would you optimise that?" makes sense.

    A turn that only a machine of the person's own has seen never goes along to a company."""

    def __init__(self, turns: int, images: int) -> None:
        self._lock = threading.Lock()
        self.chat = 0  # the conversation that was picked up
        self._turns: Deque[Tuple[str, str, bool]] = deque()
        self._images: Deque[Tuple[str, str, str, bool]] = deque()
        self.resize(turns, images)

    def resize(self, turns: int, images: int) -> None:
        with self._lock:
            self._turns = deque(self._turns, maxlen=turns)
            self._images = deque(self._images, maxlen=images)

    def resume(self, history: History, minutes: int, since: float = 0.0) -> int:
        """Pick up where the last session stopped, if it was recent and not cleared `since`."""
        oldest = max(since, time.time() - minutes * 60)
        recent = [entry for entry in history.find(limit=self._turns.maxlen or 0)
                  if entry.asked > oldest and entry.source != "practice"]
        with self._lock:
            self._turns.extend((entry.question, entry.answer, entry.own) for entry in reversed(recent))
            self.chat = recent[0].chat if recent else 0
        return len(recent)

    def add(self, question: str, answer: str, own: bool = False) -> None:
        with self._lock:
            self._turns.append((question, answer, own))

    def add_image(self, mime: str, data: str, answer: str, own: bool = False) -> None:
        with self._lock:
            self._images.append((mime, data, answer, own))

    def clear(self) -> None:
        with self._lock:
            self._turns.clear()
            self._images.clear()

    def forget(self, answer: str) -> None:
        """Leave one answer out of every later question."""
        with self._lock:
            self._turns = deque((turn for turn in self._turns if turn[1] != answer),
                                maxlen=self._turns.maxlen)
            self._images = deque((one for one in self._images if one[2] != answer),
                                 maxlen=self._images.maxlen)

    def __len__(self) -> int:
        return len(self._turns) + len(self._images)

    def messages(self, images: bool = False, last: Optional[Tuple[str, str]] = None,
                 own: bool = False) -> List[Message]:
        """`last` is the answer a follow-up is about, when it is not the newest one.

        `own` says that these messages stay with the person, so everything may go along."""
        with self._lock:
            out: List[Message] = []
            turns = [turn[:2] for turn in self._turns
                     if turn[:2] != last and (own or not turn[2])] + ([last] if last else [])
            room = _ALL
            for question, answer in reversed(turns):  # the newest matter most
                question, answer = _short(question), _short(answer)
                room -= len(question) + len(answer)
                if room < 0 and out:
                    break
                out = [Message("user", question), Message("assistant", answer)] + out
            if images:
                for mime, data, answer, stayed in self._images:
                    if stayed and not own:
                        continue
                    out += [Message("user", "An earlier screenshot.", (mime, data)),
                            Message("assistant", answer)]
            return out
