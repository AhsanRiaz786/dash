"""Takes notes while Dash listens, and has them written when the meeting is over."""

from __future__ import annotations

import queue
import sqlite3
import threading
import time
from dataclasses import asdict
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from dash_app.core import log, reports
from dash_app.core.keys import KeyStoreError
from dash_app.core.settings import Settings
from dash_app.engine import minutes, prompts, sources
from dash_app.engine.answers import Answerer, stays_here
from dash_app.engine.embed import Embedder
from dash_app.engine.errors import AnswerError, no_notes, notes_at_home
from dash_app.engine.meetings import HEARD, WRITTEN, Meeting, Meetings
from dash_app.engine.sound import RATE
from dash_app.engine.speech import Detector, Segmenter
from dash_app.engine.transcribe import Transcriber

_log = log.get("notes")
_ROOM, _ROOM_HERE = 14_000, 7_000     # characters a company's model gets at once, and a model at home
_KEEP = 20                            # seconds between two copies on disk
_WAITS = (20, 40, 65)                 # a free plan lets go again after a minute
_CLOSE = 0.3                          # how near a note has to be to a question
Emit = Callable[[str, Any], None]


class OwnVoice:
    """The person's own microphone next to the call, so that "I'll send it" becomes their task."""

    def __init__(self, source: sources.Source, transcriber: Transcriber, settings: Settings,
                 talk: minutes.Talk, busy: Callable[[], bool]) -> None:
        self._source, self._transcriber, self._settings = source, transcriber, settings
        self.talk, self._busy = talk, busy
        self._blocks: "queue.Queue[np.ndarray]" = queue.Queue(maxsize=2000)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._listen, name="own-voice", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=6)

    def _receive(self, block: np.ndarray) -> None:
        try:
            self._blocks.put_nowait(block)
        except queue.Full:
            self._blocks.get_nowait()

    def _listen(self) -> None:
        try:
            # The person's own voice is always written down here, also when a service does the call.
            self._transcriber.load(self._settings.get("audio.model"))
            segmenter = Segmenter(Detector(), self._settings.get("audio.sensitivity"))
            self._source.start(self._receive)
            while not self._stop.is_set():
                try:
                    audio = segmenter.feed(self._blocks.get(timeout=0.2))
                except queue.Empty:
                    continue
                if audio is not None:
                    self._write_down(audio)
        except Exception as error:  # the notes go on without the own side
            _log.warning("The own voice is not heard: %s", type(error).__name__)
            reports.tell(error)
            self.talk.alone = True
        finally:
            self._source.stop()

    def _write_down(self, audio: np.ndarray) -> None:
        heard = time.monotonic()
        while self._busy() and time.monotonic() - heard < 8 and not self._stop.is_set():
            time.sleep(0.1)  # a question from the call goes first
        text = self._transcriber.text(audio, self._settings.get("audio.filter"))
        if text:
            self.talk.hear(text, len(audio) / RATE + time.monotonic() - heard, minutes.ME)


class NoteTaker:
    """Emits "notes" with nothing else: whoever shows them reads the meetings again."""

    def __init__(self, settings: Settings, meetings: Meetings, answerer: Answerer, transcriber: Transcriber,
                 embedder: Embedder, emit: Emit) -> None:
        self.settings, self.meetings = settings, meetings
        self._answerer, self._transcriber, self._embedder, self._emit = answerer, transcriber, embedder, emit
        self.make_microphone = lambda: sources.create("mic", "")  # replaced in tests
        self.wait = lambda stop, seconds: stop.wait(seconds)
        self.talk: Optional[minutes.Talk] = None
        self._ident, self._kept = 0, 0.0
        self._voice: Optional[OwnVoice] = None
        self._line = threading.Lock()          # one meeting is written at a time
        self.writing: Dict[int, threading.Event] = {}
        self.problems: Dict[int, AnswerError] = {}
        self._vectors: Tuple[tuple, Any] = ((), None)

    # -- during the meeting --------------------------------------------------

    @property
    def taking(self) -> bool:
        return self.talk is not None

    @property
    def current(self) -> int:
        """The number of the meeting that is going on, once it has one."""
        return self._ident

    def forget(self) -> None:
        """Everything was deleted, also what was heard so far."""
        if self.talk is not None:
            self.talk, self._ident = minutes.Talk(), 0
            if self._voice is not None:
                self._voice.talk = self.talk

    def follow(self, busy: Callable[[], bool]) -> None:
        """Called by the listener all the time: begin or end when the switch was moved."""
        wanted = self.settings.get("notes.on")
        if wanted and self.talk is None:
            self._begin(busy)
        elif not wanted and self.talk is not None:
            self.finish()
        elif self.talk is not None and time.monotonic() - self._kept > _KEEP:
            self._keep()

    def _begin(self, busy: Callable[[], bool]) -> None:
        self.talk, self._ident, self._kept = minutes.Talk(), 0, time.monotonic()
        if self.settings.get("notes.voice") and self.settings.get("audio.source") == "system":
            try:
                self._voice = OwnVoice(self.make_microphone(), self._transcriber, self.settings, self.talk, busy)
                self._voice.start()
            except Exception as error:
                _log.warning("There is no microphone for the notes: %s", type(error).__name__)
                reports.tell(error)
                self._voice, self.talk.alone = None, True
        self._emit("notes", None)

    def hear(self, text: str, long: float) -> None:
        if self.talk is not None:
            self.talk.hear(text, long)

    def _keep(self) -> List[minutes.Line]:
        """A copy on disk, so that a fault does not cost the meeting."""
        self._kept, talk = time.monotonic(), self.talk
        lines = talk.lines() if talk else []
        if talk is None or not minutes.heard_enough(lines):
            return []
        try:
            self._ident = self._ident or self.meetings.begin(talk.began)
            self.meetings.keep(self._ident, HEARD, {"said": [asdict(line) for line in lines], "alone": talk.alone},
                               lasted=talk.lasted)
        except (sqlite3.Error, OSError) as error:
            _log.warning("The meeting could not be saved: %s", type(error).__name__)
            reports.tell(error)
        return lines

    def finish(self, write: bool = True) -> int:
        """The meeting is over. Returns its number, or 0 when hardly anything was said."""
        if self.talk is None:
            return 0
        voice, self._voice = self._voice, None
        if voice is not None:
            voice.stop()
        lines, ident = self._keep(), self._ident
        self.talk = None
        self._ident = 0
        if ident == 0 and lines:
            _log.warning("The meeting has no place on disk")
        self._emit("notes", None)
        if lines and ident and write:
            self.write(ident)
        return ident if lines else 0

    # -- afterwards ----------------------------------------------------------

    def write(self, ident: int) -> None:
        """Have the notes written, away from everything else."""
        if ident in self.writing:
            return
        stop = self.writing[ident] = threading.Event()
        self.problems.pop(ident, None)
        self._emit("notes", None)
        threading.Thread(target=self._write, args=(ident, stop), name=f"notes-{ident}", daemon=True).start()

    def drop(self, ident: int) -> None:
        """The meeting was deleted."""
        if stop := self.writing.get(ident):
            stop.set()
        self.problems.pop(ident, None)

    def _write(self, ident: int, stop: threading.Event) -> None:
        try:
            with self._line:
                one = self.meetings.get(ident)
                if one is None or one.state != HEARD or stop.is_set():
                    return
                lines = [minutes.Line(**line) for line in one.notes["said"]]
                own = []
                names = [name.strip() for name in self.settings.get("notes.name").split(",") if name.strip()]

                def ask(piece: str, number: int, count: int) -> str:
                    return self._ask(lambda _own: prompts.minutes(piece, names, number, count), own, stop)

                def sum_up(gists: List[str]) -> str:
                    return self._ask(lambda _own: prompts.gist(gists), own, stop)

                room = _ROOM_HERE if stays_here(self.settings) else _ROOM
                notes = minutes.write(lines, ask, sum_up, room, names, stop)
                if notes is None or stop.is_set():
                    return
                title = notes.pop("title")[:90] or "Meeting"
                notes["alone"] = one.notes.get("alone", False)
                if self.settings.get("notes.text"):  # otherwise only the words behind each entry stay
                    notes["lines"] = one.notes["said"]
                if self.meetings.keep(ident, WRITTEN, notes, title=title, own=all(own)):
                    self._emit("noted", {"id": ident, "title": title,
                                         "mine": sum(item["mine"] for item in notes["tasks"])})
        except AnswerError as problem:
            self.problems[ident] = problem
        except KeyStoreError as error:
            self.problems[ident] = AnswerError(error.kind, error.message, error.fix)
        except Exception:
            _log.exception("The notes could not be written")
            self.problems[ident] = AnswerError("fault", "The notes could not be written.", "Try again.")
        finally:
            self.writing.pop(ident, None)
            self._emit("notes", None)

    def _ask(self, build: Any, own: List[bool], stop: threading.Event) -> str:
        """Ask for one piece. Nobody waits at the screen, so a limit is waited out."""
        for wait in (*_WAITS, None):
            try:
                answer = self._answerer.ask(build, "notes", lambda _text: None, stop)
                own.append(answer.own)
                return answer.text
            except AnswerError as problem:
                if problem.kind != "limit" or wait is None or self.wait(stop, wait):
                    raise
        return ""

    # -- questions about it --------------------------------------------------

    def tell(self, question: str, own: bool, ident: int = 0) -> Tuple[str, List[str]]:
        """The notes of one meeting with its transcript, or of all of them, and what to call them."""
        there = [one for one in self.meetings.list() if one.state == WRITTEN and (not ident or one.id == ident)]
        if not there:
            raise no_notes()
        found = [one for one in there if own or not one.own]
        if not found:
            raise notes_at_home()
        room = _ROOM_HERE if own else _ROOM

        def text(one: Meeting) -> str:
            when = time.strftime("%A %d %B %Y, %H:%M", time.localtime(one.began))
            return f"Meeting on {when}, {max(1, round(one.lasted / 60))} minutes\n{minutes.as_text(one.title, one.notes)}"

        if ident:
            notes = text(found[0])[:room]
            said = minutes.excerpt(found[0].notes, question, room - len(notes))
            return notes + (f"\n\nTranscript\n{said}" if said else ""), [found[0].title]
        asked = minutes.words(question)
        texts = {one.id: text(one) for one in found}
        newest = {one.id for one in found[:3]}
        order = sorted(found, key=lambda one: (-len(asked & minutes.words(texts[one.id])) - 2 * (one.id in newest), -one.began))
        kept = []
        for one in order:
            if room < len(texts[one.id]) and kept:
                continue
            kept.append(one)
            room -= len(texts[one.id])
        kept.sort(key=lambda one: -one.began)
        return "\n\n---\n\n".join(texts[one.id][:_ROOM] for one in kept), [kept[0].title if len(kept) == 1 else f"the notes of {len(kept)} meetings"]

    def find(self, question: str, own: bool, count: int = 4) -> List[Tuple[str, str]]:
        """What was agreed that fits this question, with the name of the meeting."""
        facts = self.meetings.facts(own)[:600]
        if not facts:
            return []
        texts = tuple(text for text, _title, _began in facts)
        if texts != self._vectors[0]:
            # The title says what it was about, which the entries themselves often leave out.
            self._vectors = texts, self._embedder.sentences([f"{title}: {text}" for text, title, _began in facts])
        scores = self._vectors[1] @ self._embedder.sentences([question])[0]
        asked = minutes.words(question)
        scores = scores + 0.15 * np.array([len(asked & minutes.words(f"{title} {text}")) for text, title, _began in facts], np.float32) / max(1, len(asked))
        out = []
        for n in np.argsort(-scores)[:count]:
            if scores[n] > _CLOSE:
                text, title, began = facts[n]
                out.append((f"From the meeting “{title}” on {time.strftime('%A %d %B', time.localtime(began))}. {text}", f"Notes: {title}"))
        return out
