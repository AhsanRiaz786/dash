"""The person's own documents: stored as passages, searched by meaning."""

from __future__ import annotations

import contextlib
import hashlib
import re
import shutil
import sqlite3
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from dash_app.core import paths, store
from dash_app.engine import documents
from dash_app.engine.embed import Embedder

KINDS = ("resume", "notes", "code")
_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents(
  id TEXT PRIMARY KEY, name TEXT, kind TEXT, passages INTEGER, added REAL);
CREATE TABLE IF NOT EXISTS passages(
  document TEXT REFERENCES documents(id) ON DELETE CASCADE,
  position INTEGER, text TEXT, vector BLOB);
CREATE INDEX IF NOT EXISTS passages_document ON passages(document);
"""
_WORD = re.compile(r"[a-z0-9+#.]{3,}")
_MIN_MATCH = 0.18  # below this a passage is unrelated and would only confuse


@dataclass(frozen=True)
class Document:
    id: str
    name: str
    kind: str
    passages: int
    added: float
    renewed: bool = False  # it took the place of an older file with the same name


class Removed(Exception):
    """The document was deleted while it was being read."""


class Library:
    def __init__(self, embedder: Embedder, file: Optional[Path] = None) -> None:
        self._embedder = embedder
        self._lock = threading.RLock()
        self._file = file or paths.database_file()
        self._db = store.open_database(self._file, _SCHEMA)
        self._cache = self._listed = None
        self._cleared, self._removed = 0, {}  # how often, so that a slow reader notices
        self._loose: List[Path] = []  # copies that only the stand-in in memory knows about

    def _mark(self, ident: str) -> tuple:
        return self._cleared, self._removed.get(ident, 0)

    def close(self) -> None:
        """A copy that no list knows about would stay for ever, so it goes."""
        with self._lock:
            for kept in self._loose:
                with contextlib.suppress(OSError):
                    kept.unlink(missing_ok=True)
            self._db.close()

    def rejoin(self) -> bool:
        """Move documents from memory into the file. Raises while the file is still busy."""
        if not store.in_memory(self._db):
            return False
        real = store.reopen(self._file, _SCHEMA)
        with self._lock:
            def carry(real: sqlite3.Connection) -> None:
                for table, marks in (("documents", "?,?,?,?,?"), ("passages", "?,?,?,?")):
                    rows = self._db.execute(f"SELECT * FROM {table}").fetchall()
                    if table == "documents":
                        real.executemany("DELETE FROM documents WHERE id=?", [row[:1] for row in rows])
                    real.executemany(f"INSERT INTO {table} VALUES({marks})", rows)

            self._db = store.move(self._db, real, carry)
            self._cache = self._listed = None
            self._loose.clear()
            return True

    def list(self) -> List[Document]:
        """Newest first. Reads the file only after a change."""
        with self._lock:
            if self._listed is None:
                rows = self._db.execute(
                    "SELECT id, name, kind, passages, added FROM documents ORDER BY added DESC")
                self._listed = [Document(*row) for row in rows]
            return list(self._listed)

    def add(self, source: Path, kind: str = "",
            on_progress: Callable[[float], None] = lambda part: None) -> Document:
        """Copy the file into Dash, read it and index it. Same content is replaced.

        Without a kind, the name and the text decide."""
        if kind and kind not in KINDS:
            raise ValueError(f"Unknown document kind: {kind}")
        cleared = self._cleared
        text = documents.read_text(source, lambda part: on_progress(part * 0.5))
        ident = hashlib.sha256(source.read_bytes()).hexdigest()[:20]
        kept = paths.documents_dir() / f"{ident}{source.suffix.lower()}"
        mark, new = (cleared, self._removed.get(ident, 0)), not kept.exists()
        try:
            return self._index(ident, source.name, kind or documents.kind_of(source.name, text), text,
                               lambda part: on_progress(0.5 + part * 0.5), mark,
                               lambda: shutil.copyfile(source, kept) if new else None)
        except BaseException:  # stopped, deleted or failed: no copy may stay behind
            if new:
                kept.unlink(missing_ok=True)
            raise

    def _older(self, ident: str, name: str, text: str) -> List[Tuple[str, str]]:
        """Earlier versions: the same file name and mostly the same words. Two different notes both stay."""
        words, found = set(_WORD.findall(text.lower())), []
        for old, kind in self._db.execute("SELECT id, kind FROM documents WHERE id!=? AND lower(name)=lower(?)",
                                          (ident, name)).fetchall():
            rows = self._db.execute("SELECT text FROM passages WHERE document=?", (old,)).fetchall()
            known = set(_WORD.findall(" ".join(row[0] for row in rows).lower()))
            if known and words and len(known & words) >= 0.5 * min(len(known), len(words)):
                found.append((old, kind))
        return found

    def _index(self, ident: str, name: str, kind: str, text: str,
               on_progress: Callable[[float], None], mark: tuple,
               keep: Callable[[], object] = lambda: None) -> Document:
        on_progress(0.02)
        passages = documents.split(text)
        vectors = []
        for start in range(0, len(passages), 16):
            vectors.append(self._embedder.sentences(passages[start:start + 16]))
            on_progress(min(1.0, (start + 16) / len(passages)))
        stacked = np.concatenate(vectors)
        with self._lock, self._db:
            if self._mark(ident) != mark:
                raise Removed
            older = self._older(ident, name, text)
            kind = older[0][1] if older else kind  # it stays what the person said it is
            document = Document(ident, name, kind, len(passages), time.time(), bool(older))
            keep()
            if store.in_memory(self._db):
                self._loose.extend(paths.documents_dir().glob(f"{ident}.*"))
            self._db.execute("DELETE FROM documents WHERE id=?", (ident,))
            self._db.execute("INSERT INTO documents VALUES(?,?,?,?,?)",
                             (ident, name, kind, len(passages), document.added))
            self._db.executemany("INSERT INTO passages VALUES(?,?,?,?)", [
                (ident, position, passage, stacked[position].tobytes())
                for position, passage in enumerate(passages)])
            self._db.executemany("DELETE FROM documents WHERE id=?", [(old,) for old, _kind in older])
            self._cache = self._listed = None
        for old, _kind in older:
            for copy in paths.documents_dir().glob(f"{old}.*"):
                with contextlib.suppress(OSError):  # another program holds it, and nothing points to it any more
                    copy.unlink(missing_ok=True)
        return document

    def reindex(self, on_progress: Callable[[float], None] = lambda part: None) -> int:
        """Rebuild every document from the copies Dash keeps. Returns how many."""
        with self._lock:
            entries = [(entry, self._mark(entry.id)) for entry in self.list()]
        for number, (entry, mark) in enumerate(entries):
            kept = next(paths.documents_dir().glob(f"{entry.id}.*"), None)
            if kept is None:
                continue
            try:
                self._index(entry.id, entry.name, entry.kind, documents.read_text(kept),
                            lambda part, n=number: on_progress((n + part) / len(entries)), mark)
            except Removed:
                continue
        on_progress(1.0)
        return len(entries)

    def set_kind(self, ident: str, kind: str) -> None:
        if kind not in KINDS:
            raise ValueError(f"Unknown document kind: {kind}")
        with self._lock, self._db:
            self._db.execute("UPDATE documents SET kind=? WHERE id=?", (kind, ident))
            self._cache = self._listed = None

    def remove(self, ident: str) -> None:
        """Raises while another program holds the copy. The document then stays in the list."""
        with self._lock:
            self._removed[ident] = self._removed.get(ident, 0) + 1
            for kept in paths.documents_dir().glob(f"{ident}.*"):
                kept.unlink(missing_ok=True)
            with self._db:
                self._db.execute("DELETE FROM documents WHERE id=?", (ident,))
            self._cache = self._listed = None

    def clear(self) -> None:
        """Raises when a copy or the file still holds something. What could not go stays in the list."""
        with self._lock:
            self._cleared += 1
            self._db = store.back_to_file(self._db, self._file, _SCHEMA)
            held: Dict[str, OSError] = {}
            for kept in paths.documents_dir().iterdir():
                try:
                    kept.unlink(missing_ok=True)
                except OSError as error:
                    held[kept.stem] = error
            with self._db:
                self._db.executemany("DELETE FROM documents WHERE id=?", [
                    (entry.id,) for entry in self.list() if entry.id not in held])
            self._cache = self._listed = None
            self._db.execute("VACUUM")  # gives the space back
            for error in held.values():
                raise error

    def _load(self):
        with self._lock:
            if self._cache is None:
                rows = self._db.execute(
                    "SELECT p.text, d.kind, d.name, p.vector FROM passages p "
                    "JOIN documents d ON d.id = p.document").fetchall()
                vectors = (np.frombuffer(b"".join(row[3] for row in rows), np.float32)
                           .reshape(len(rows), -1) if rows else np.zeros((0, 384), np.float32))
                self._cache = ([row[:3] for row in rows], vectors)
            return self._cache

    def texts(self, most: int = 400) -> List[str]:
        """What the documents say, piece by piece."""
        return [row[0] for row in self._load()[0][:most]]

    def search(self, query: str, count: int, kind: str = "") -> List[str]:
        return [text for text, _name in self.find(query, count, kind)]

    def find(self, query: str, count: int, kind: str = "") -> List[Tuple[str, str]]:
        """The passages closest in meaning, nudged up when they share key words, with their file names."""
        rows, vectors = self._load()
        if not rows:
            return []
        scores = vectors @ self._embedder.sentences([query])[0]
        words = set(_WORD.findall(query.lower()))
        if words:
            shared = [len(words & set(_WORD.findall(row[0].lower()))) for row in rows]
            scores = scores + 0.15 * np.array(shared, np.float32) / len(words)
        if kind:
            scores = np.where([row[1] == kind for row in rows], scores, -1.0)
        order = np.argsort(-scores)[:count]
        floor = 0.0 if kind else _MIN_MATCH  # a resume always helps a personal question
        return [(rows[i][0], rows[i][2]) for i in order if scores[i] > floor]
