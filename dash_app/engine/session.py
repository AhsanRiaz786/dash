"""Listening from start to stop: sound in, answers out.

Threads
- the sound card thread only puts blocks in a queue;
- the listener thread finds utterances and writes them down;
- each question is answered on its own thread, so listening never pauses.

Everything the interface needs to know arrives through one callback, `emit`.
"""

from __future__ import annotations

import queue
import re
import sqlite3
import threading
import time
from collections import deque
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from dash_app.core import log, reports
from dash_app.core.keys import KeyStoreError
from dash_app.core.settings import Settings
from dash_app.engine import prompts, sources, stt, vocabulary
from dash_app.engine.answers import Answerer, Build
from dash_app.engine.catalog import UNDERSTANDING, needed
from dash_app.engine.embed import Embedder
from dash_app.engine.errors import AnswerError, stayed_home
from dash_app.engine.history import History, Memory, new_chat
from dash_app.engine.library import Library
from dash_app.engine.meetings import Meetings
from dash_app.engine.notetaker import NoteTaker
from dash_app.engine.onscreen import OnScreen
from dash_app.engine.question import NOISE, PERSONAL, TECHNICAL, QuestionClassifier, looks_like_one
from dash_app.engine.sound import BLOCK, RATE, loudness
from dash_app.engine.speech import Detector, Segmenter
from dash_app.engine.stt.ear import Ear, Lost
from dash_app.engine.transcribe import Transcriber

_log = log.get("session")
_SPENT = 0.6  # seconds of silence that have passed when the end of a sentence is found
_SILENCE = np.zeros(BLOCK, np.float32)
_QUIET_SECONDS, _AUDIBLE = 8, 0.2  # when to mention that nothing is coming in
_CHECK, _GONE, _SLEPT = 3, 3, 20  # seconds between looks at the device, without a block from a microphone, and without a turn of the loop
# Only for typed questions before the question model is on this computer.
# A typed question that is likely to be about the person's own meetings.
_ABOUT_MEETINGS = re.compile(r"\b(my|our|the|last|yesterday'?s|today'?s|this) (\w+ )?(meetings?|calls?|notes)\b|\b(we|they|i|did \w+) "
                             r"(decided?|agreed?|promised?|said i)\b|\baction items?\b|\bmy (open )?(tasks?|to[- ]?dos?)\b|"
                             r"\bstill (have|need) to do\b", re.I)
_ABOUT_YOU = re.compile(
    r"\b(yourself|have you|did you|are you|do you|would you say|(tell|describe|give) .*\btime|"
    r"your (\w+ )?(experience|background|strength|weakness|project|role|job|team|career|goal|resume|cv))",
    re.IGNORECASE)
# The person asks about themselves in their own words.
_ABOUT_ME = re.compile(
    r"\b(who am i\b|(tell|remind) me about (me\b|myself)|about myself\b|introduce (me|myself)\b|(what|how much|do|does) (do )?(you|dash) know about me\b|"
    r"(what('s| is| are|s)|tell me|sum up|describe) my (own )?(\w+ )?(name|job|role|background|experience|strengths?|weakness(es)?|skills?|career|resume|cv|profile)\b|"
    r"what do i do for (a living|work))", re.IGNORECASE)
# The question is about something that everybody can see.
_POINTS = re.compile(
    r"\bon (the|my|your|this|our) (screen|slide|page|board)\b|\b(look(ing)? at|see) (this|that|these|here|it)\b|"
    r"\b(shown|see|looking at|written) here\b|\bon screen\b|"
    r"\b(this|that|these|those|the) (screen|slide|chart|graph|diagram|picture|drawing|mock-?up|spreadsheet|dashboard|"
    r"screenshot)s?\b|\b(this|these|that) (\w+ )?(code|function|snippet|query|error|table|figure|image)s?\b", re.IGNORECASE)
_WITHOUT = ("rejected", "too_big", "model_gone", "empty", "server", "limit")  # worth asking again without the picture
Emit = Callable[[str, Any], None]


class Session:
    """States: off, starting, listening, hearing. Answers have their own events."""

    def __init__(self, settings: Settings, library: Library, history: History,
                 embedder: Embedder, emit: Emit, meetings: Optional[Meetings] = None) -> None:
        self.settings, self.library, self.history = settings, library, history
        self.secret = False  # this conversation is not to be saved
        self.answerer = Answerer(settings)
        self.memory = Memory(settings.get("memory.turns"), settings.get("memory.images"))
        if settings.get("memory.resume") and settings.get("history.save"):
            self.memory.resume(history, settings.get("memory.resume_minutes"),
                               settings.get("memory.since"))
        self.transcriber = Transcriber()
        self._embedder = embedder
        self._classifier: Optional[QuestionClassifier] = None
        self._sorting = threading.Lock()
        self._emit = emit
        self.notes = NoteTaker(settings, meetings, self.answerer, self.transcriber, embedder, emit) if meetings else None
        self._blocks: "queue.Queue[np.ndarray]" = queue.Queue(maxsize=2000)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._running: Dict[int, threading.Event] = {}  # answers on their way
        self._answer_lock = threading.Lock()
        self._number = 0
        self.chat = self.memory.chat    # the conversation that the next answer belongs to, 0 before its first
        self.state = "off"
        self.closing = False  # Dash is being closed, so nothing new may begin
        self._expected: Tuple[tuple, str] = ((), "")
        self.make_source = sources.create  # replaced in tests
        self.look: Callable[[], Optional[Tuple[str, str]]] = lambda: None  # a picture of the screen, from the interface
        self.screen = OnScreen(settings, self.answerer, lambda: self.look())

    # -- listening ---------------------------------------------------------

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self) -> None:
        if self.running:
            return
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._listen, args=(self._stop,),
                                        name="listener", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread, self._thread = self._thread, None
        if self.state == "starting":  # the files finish loading by themselves, nobody waits for that
            self._set_state("off")
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=4)
        if self._thread is None:  # otherwise it was started again in the meantime
            self._set_state("off")

    def _set_state(self, state: str) -> None:
        if state != self.state:
            self.state = state
            self._emit("state", state)

    def warm_up(self) -> None:
        """Load the models, so the first question is not the slow one."""
        if stt.stt_needs_local_models(self.settings):
            if not self._at_home():
                raise AnswerError("no_models", "The speech files are not on this computer yet.",
                                  "Download them in Settings, Listening.")
            self.transcriber.load(self.settings.get("audio.model"))
        self._sorter()
        self._expect()

    def _at_home(self) -> bool:
        """The files to write speech down on this computer are here."""
        return all(item.ready for item in needed(self.settings.get("audio.model")))

    def _names(self) -> List[str]:
        """What a speech service may know: the person's own words, and the names on the screen if that is on.
        What Dash found in the documents never goes there."""
        return list(dict.fromkeys([*vocabulary.written(self.settings.get("audio.words")), *self.screen.names]))

    def look_around(self) -> None:
        """Learn the names on the screen for something said outside a meeting, if the person wants that."""
        if self.state == "off":
            self.screen.begin()
            self.screen.follow(True)

    def names(self) -> List[str]:
        return self._names()

    def write_down(self, audio: np.ndarray, strictness: int = 20) -> str:
        """One finished recording, by the chosen service or else by this computer."""
        if not len(audio):
            return ""
        if not stt.stt_needs_local_models(self.settings):
            try:
                return stt.transcribe_clip(self.settings, audio, strictness, self._names())
            except AnswerError as problem:
                if not self._at_home():
                    raise
                _log.warning("A recording was written down here instead: %s", problem.kind)
        self.transcriber.load(self.settings.get("audio.model"))
        self._expect()
        return self.transcriber.text(audio, strictness)

    def service(self) -> Optional[stt.LiveSTT]:
        """A live line to the chosen service, not yet opened. None when it takes whole recordings only."""
        if self.settings.get("stt.provider") not in stt.STREAMING_PROVIDERS:
            return None
        return stt.create_stream(self.settings, self._names())

    def _expect(self) -> None:
        """Tell the recogniser on this computer which names may come up."""
        get = self.settings.get
        try:
            learn, use = get("audio.learn"), get("documents.use")
            files = tuple(one.id for one in self.library.list()) if learn and use else ()
            seen = self.screen.names
            basis = (get("audio.words"), learn, get("profile.goal"), get("profile.about"), files, tuple(seen), get("notes.name"))
            if basis == self._expected[0]:
                return
            own = list(dict.fromkeys([*vocabulary.written(basis[6]), *vocabulary.written(basis[0])]))
            texts = [basis[2], basis[3], *(self.library.texts() if files else [])] if learn else []
            more = [word for word in dict.fromkeys([*seen, *vocabulary.found(texts)]) if word not in own]
            # The last words count most, so the person's own come at the end.
            self._expected = basis, vocabulary.sentence([*reversed(more), *own])
            self.transcriber.hint = self._expected[1]
        except Exception as error:  # hearing goes on without them
            _log.warning("The words to expect could not be read: %s", type(error).__name__)
            reports.tell(error)

    def _sorter(self) -> Optional[QuestionClassifier]:
        """What tells questions apart, loaded on first use. None before its files are here."""
        with self._sorting:
            if self._classifier is None and UNDERSTANDING.ready:
                self._embedder.load()
                self._classifier = QuestionClassifier(self._embedder)
            return self._classifier

    def _receive(self, block: np.ndarray) -> None:
        try:
            self._blocks.put_nowait(block)
        except queue.Full:  # over a minute behind: drop the oldest sound
            self._blocks.get_nowait()

    def _hearer(self) -> Optional[Ear]:
        """The speech service, already connected. None when this computer does the writing."""
        if stt.stt_needs_local_models(self.settings):
            return None
        # With nothing to fall back on it is worth trying longer.
        live = stt.create_stream(self.settings, self._names(), 6.0 if self._at_home() else 45.0)
        return Ear(live, lambda away: self._emit("away", away))

    def _listen(self, stop: threading.Event) -> None:
        source = ear = None
        try:
            if stop.is_set():
                return
            self._set_state("starting")
            self.screen.begin()
            self.warm_up()
            if stop.is_set():  # stopped while the files were loading
                return
            waiting = np.zeros(0, np.float32)
            try:
                ear = self._hearer()
            except AnswerError as problem:
                self._fall_back(problem)
            if stop.is_set():
                return
            source = self._open()
            segmenter = Segmenter(Detector(), self.settings.get("audio.sensitivity"))
            if stop.is_set():
                return
            self._set_state("listening")
            parts: List[str] = []
            if ear is not None:
                try:
                    self._loop(stop, source, segmenter, parts, ear)
                except Lost as lost:
                    # This computer goes on, first with what the service never wrote down.
                    ear.stop()
                    self._emit("away", False)
                    waiting = lost.sound if ear.live.streaming else np.concatenate([lost.sound, segmenter.unfinished()])
                    ear = None
                    self._fall_back(lost.problem)
                    segmenter = Segmenter(Detector(), self.settings.get("audio.sensitivity"))
            if ear is None:
                self._loop(stop, source, segmenter, parts, None, waiting)
        except (sources.AudioError, AnswerError) as problem:
            self._emit("problem", problem)
        except Exception as error:
            _log.exception("Listening stopped")
            self._emit("problem", AnswerError(
                "listening", "Dash stopped listening because of a fault.",
                f"Start again. If it keeps happening, send the log ({type(error).__name__})."))
        finally:
            if source is not None:
                source.stop()
            if ear is not None:
                ear.stop()
            self.screen.end()
            if self.notes:
                self.notes.finish(write=not self.closing)
            if not stop.is_set():
                self._set_state("off")

    def _fall_back(self, problem: AnswerError) -> None:
        """The service is of no use, so this computer writes the rest down, if it can."""
        if not self._at_home():
            raise problem
        _log.warning("The speech service was given up: %s", problem.kind)
        self.transcriber.load(self.settings.get("audio.model"))
        self._emit("switched", problem)

    def _open(self) -> sources.Source:
        while not self._blocks.empty():
            self._blocks.get_nowait()
        source = self.make_source(self.settings.get("audio.source"),
                                  self.settings.get("audio.device"))
        source.start(self._receive)
        self._emit("source", source.label)
        return source

    def _loop(self, stop: threading.Event, source: sources.Source, segmenter: Segmenter,
              parts: Optional[List[str]] = None, ear: Optional[Ear] = None,
              waiting: Sequence[float] = ()) -> None:
        """`ear` is the service that writes everything down. Without it this computer does.
        `waiting` is sound from before, which comes first."""
        parts = [] if parts is None else parts
        before_now = deque(np.asarray(waiting[at:at + BLOCK], np.float32) for at in range(0, len(waiting) - BLOCK + 1, BLOCK))
        names: List[str] = self._names() if ear else []
        shown, spoken_at = "", 0.0
        quiet_since = arrived = before = time.monotonic()
        reopened = 0.0
        checked = started = time.monotonic()
        audible = hinted = False
        while not stop.is_set():
            if before_now:
                blocks = [before_now.popleft()]
                arrived = time.monotonic()
            else:
                try:
                    blocks = [self._blocks.get(timeout=0.1)]
                    arrived = time.monotonic()
                except queue.Empty:
                    blocks = [_SILENCE] * 3  # Windows sends nothing at all while nothing plays
            segmenter.set_sensitivity(self.settings.get("audio.sensitivity"))  # it may just have moved
            if self.notes:
                self.notes.follow(lambda: self.state == "hearing" or not self._blocks.empty())
            level = loudness(blocks[0])
            self._emit("level", level)
            audible = audible or level > _AUDIBLE
            if hinted == audible and (audible or time.monotonic() - started > _QUIET_SECONDS):
                hinted = not audible
                self._emit("silent", hinted)
            was_speaking = segmenter.speaking
            audio = None
            for block in blocks:
                audio = segmenter.feed(block) if audio is None else audio
            now = time.monotonic()
            if segmenter.speaking or was_speaking:
                quiet_since = now
                spoken_at = now
            self._set_state("hearing" if segmenter.speaking else "listening")
            self.screen.follow(now - spoken_at < 30)
            if ear:
                if names != self._names():
                    names = self._names()
                    ear.live.expect(names)
                ended = was_speaking and not segmenter.speaking
                if ended:
                    quiet_since = now - _SPENT
                for text, seconds in ear.step(blocks, audio, segmenter.speaking, ended, now,
                                              self.settings.get("audio.filter")):
                    parts.append(text)
                    if self.notes:
                        self.notes.hear(text, seconds)
                saying = " ".join([*parts, ear.interim]).strip()
                if saying != shown:
                    shown = saying
                    if saying:
                        self._emit("heard", saying)
                over = ear.over and self.settings.get("stt.fast_end")
                if parts and not segmenter.speaking and self._blocks.empty() and (
                        over or not ear.waiting and now - quiet_since >= self.settings.get("question.pause")):
                    self._consider(parts)
                    parts, shown = [], ""
            elif audio is not None:
                self._expect()
                text = self.transcriber.text(audio, self.settings.get("audio.filter"))
                if text:
                    parts.append(text)
                    if self.notes:
                        self.notes.hear(text, len(audio) / RATE)
                    self._emit("heard", " ".join(parts))
                quiet_since = now - _SPENT  # writing it down is no reason to wait longer
            elif parts and now - quiet_since >= self.settings.get("question.pause") and self._blocks.empty() \
                    and not before_now:
                self._consider(parts)
                parts = []
            slept, before = now - before > _SLEPT, now
            if (now - checked > _CHECK and not segmenter.speaking) or slept:
                checked = now
                gone = source.steady and now - arrived > _GONE
                if gone and reopened and now - reopened < 20:
                    raise sources.AudioError(
                        f"Dash no longer hears {source.label or 'the microphone'}.",
                        "Connect it again or choose another one in Settings, Listening.")
                trouble = source.trouble()
                if trouble:
                    raise trouble
                if gone or slept or source.moved():
                    reopened = now if gone else reopened
                    source.stop()
                    source.start(self._receive)
                    arrived = time.monotonic()
                    self._emit("source", source.label)

    # -- questions -----------------------------------------------------------

    def _find_question(self, parts: List[str]) -> tuple:
        """The question in what was heard, leaving out any chatter before it."""
        if not self._sorter():  # its files are not here, which a speech service does not need
            text = " ".join(parts)
            return text, (PERSONAL if _ABOUT_YOU.search(text) else TECHNICAL) if looks_like_one(text) else NOISE
        self._classifier.meetings = self.settings.get("question.meetings")
        for start in range(len(parts)):
            text = " ".join(parts[start:])
            kind, confidence = self._classifier.classify(text)
            if kind != NOISE and confidence >= self.settings.get("question.confidence"):
                return text, kind
        return " ".join(parts), NOISE

    def _consider(self, parts: List[str]) -> None:
        text, kind = self._find_question(parts)
        if kind == NOISE:
            self._emit("ignored", text)
        elif not self.settings.get("answer.auto"):
            self._emit("waiting", text)
        else:
            self.ask(text, personal=kind == PERSONAL)

    def ask(self, text: str, personal: Optional[bool] = None, source: str = "voice",
            after: Optional[Tuple[str, str]] = None, about: str = "", stayed: bool = False,
            title: str = "", scope: Tuple[str, int] = ("all", 0)) -> None:
        """Answer in the background. `after` is the question and answer this one follows up on.

        `about` is the question that began it, and `title` what the history calls this one.
        `scope` is what to answer from: "all", "documents", "meetings", or "meeting" with its number.
        `stayed` means that no company has seen `after`, so none may get it now.
        """
        told: Dict[str, Any] = {}
        self._run(source, text, lambda own: self._question(text, personal, after, stayed, own, told, scope if source == "typed" else ("", 0)),
                  title=title, about=about, told=told,
                  look=source == "voice" and self.settings.get("screen.look") and bool(_POINTS.search(text)))

    def ask_selection(self, text: str) -> None:
        get = self.settings.get
        self._run("text", text, lambda own: prompts.selection(
            text, about=get("profile.about") if self._about_the_person(text) else "", name=get("notes.name"),
            history=self.memory.messages(own=own), length=get("answer.length"), style=get("answer.style")))

    def ask_image(self, mime: str, data: str) -> int:
        return self._run("screen", "Screenshot", lambda own: prompts.image(
            mime, data, history=self.memory.messages(images=True, own=own),
            length=self.settings.get("answer.length"), style=self.settings.get("answer.style")),
            picture=(mime, data))

    def _about_the_person(self, text: str) -> bool:
        if _ABOUT_ME.search(text[:600]):
            return True
        try:
            sorter = self._sorter()
            if sorter:
                return sorter.classify(text[:600])[0] == PERSONAL
        except Exception as error:  # a damaged file on this computer is no reason not to answer
            _log.warning("The question could not be sorted: %s", type(error).__name__)
            reports.tell(error)
        return bool(_ABOUT_YOU.search(text[:600]))

    def _question(self, text: str, personal: Optional[bool],
                  after: Optional[Tuple[str, str]] = None, stayed: bool = False,
                  own: bool = False, told: Optional[Dict[str, Any]] = None, scope: Tuple[str, int] = ("", 0)) -> list:
        """`told` receives what went along: the names of the documents, or that nothing is known."""
        if after and stayed and not own:
            raise stayed_home()
        get = self.settings.get
        meant = scope[0] == "all" and get("documents.use") and bool(_ABOUT_MEETINGS.search(text))
        if self.notes and (meant or scope[0] in ("meetings", "meeting")):
            try:
                notes, names = self.notes.tell(text, own, scope[1] if scope[0] == "meeting" else 0)
                if told is not None:
                    told["used"] = names
                return prompts.about_meetings(text, notes, history=self.memory.messages(last=after, own=own),
                                              today=time.strftime("%A %d %B %Y"), loose=meant)
            except AnswerError:
                if not meant:
                    raise
        if personal is None:
            personal = self._about_the_person(text)
        passages: List[str] = []
        if get("documents.use"):
            count = get("documents.passages") * (2 if scope[0] == "documents" else 1)
            try:
                found = personal and self.library.find(text, count + 2, "resume") \
                    or self.library.find(text, count)
                passages = [passage for passage, _name in found]
                if told is not None:
                    told["used"] = list(dict.fromkeys(name for _passage, name in found))
            except Exception as error:  # busy or damaged: an answer without them beats none
                _log.warning("The documents could not be searched: %s", type(error).__name__)
                reports.tell(error)
                if told is not None:
                    told["unread"] = bool(self._documents())
        known = bool(passages)
        if self.notes and get("documents.use") and self._classifier and scope[0] != "documents":
            try:
                agreed = self.notes.find(text, own)
                passages = [*passages, *(passage for passage, _name in agreed)]
                if told is not None:
                    told["used"] = list(dict.fromkeys([*told.get("used", []), *(name for _passage, name in agreed)]))
            except Exception as error:
                _log.warning("The notes could not be searched: %s", type(error).__name__)
                reports.tell(error)
        if told is not None:
            told["stranger"] = bool(personal and not known and not told.get("unread")
                                    and not get("profile.about").strip())
        return prompts.question(
            text, personal=personal, passages=passages, about=get("profile.about"), name=get("notes.name"),
            goal=get("profile.goal"), history=self.memory.messages(last=after, own=own),
            style=get("answer.style"), length=get("answer.length"),
            picture=(told or {}).get("picture"), names=self._names() if self.screen.on else ())

    def _documents(self) -> bool:
        try:
            return bool(self.library.list())
        except sqlite3.Error:
            return True  # they cannot even be counted

    def cancel_answer(self, number: Optional[int] = None) -> None:
        """Stop one answer, or all of them. The interface hears at once, whatever the network does."""
        with self._answer_lock:
            wanted = list(self._running) if number is None else [number]
            stopped = [(one, self._running.pop(one)) for one in wanted if one in self._running]
        for one, cancel in stopped:
            cancel.set()
            self._emit("cancelled", one)

    def start_fresh(self) -> None:
        """Forget the conversation, also after a restart. Saved history stays."""
        self.cancel_answer()
        self.memory.clear()
        self.chat, self.secret = 0, False
        self.settings.set("memory.since", time.time())

    @property
    def untouched(self) -> bool:
        """Nothing was asked since Dash started, so its conversation is still the one from before."""
        return bool(self.chat) and self.chat == self.memory.chat and self._number == 0

    def carry_on(self, ident: int) -> List[Any]:
        """Take up the conversation that an answer in the history belongs to. Returns it, oldest first."""
        entries = self.history.conversation(ident)
        if entries:
            self.start_fresh()
            self.chat = entries[0].chat or new_chat()
            if not entries[0].chat:
                self.history.join(ident, self.chat)
            for entry in entries:
                self.memory.add(entry.question, entry.answer, entry.own)
        return entries

    def _run(self, source: str, question: str, build: Build,
             picture: Optional[tuple] = None, title: str = "", about: str = "",
             told: Optional[Dict[str, Any]] = None, look: bool = False) -> int:
        with self._answer_lock:
            self._number += 1
            number = self._number
            cancel = self._running[number] = threading.Event()
            self.chat = self.chat or new_chat()
            chat = self.chat
        self._emit("asked", {"id": number, "question": question, "source": source,
                             "about": about})
        threading.Thread(target=self._answer, name=f"answer-{number}", daemon=True,
                         args=(number, source, question, build, picture, cancel, title or question,
                               {} if told is None else told, look, chat, self.secret)).start()
        return number

    def _with_screen(self, build: Build, purpose: str, show: Callable[[str], None],
                     cancel: threading.Event, told: Dict[str, Any]):
        """Send a picture of the screen along. A model that cannot read it gets the words alone."""
        try:
            seen = self.look()
        except Exception as error:  # the question matters more than its picture
            _log.warning("The screen could not be read: %s", type(error).__name__)
            reports.tell(error)
            seen = None
        if seen:
            told["picture"] = seen
            try:
                answer = self.answerer.ask(build, "image", show, cancel)
                told["saw"] = True
                return answer
            except AnswerError as error:
                if error.kind not in _WITHOUT or cancel.is_set():
                    raise
                _log.info("Asked again without the picture: %s", error.kind)
            finally:
                told.pop("picture", None)
        told["unseen"] = True
        return self.answerer.ask(build, purpose, show, cancel)

    def _answer(self, number: int, source: str, question: str, build: Build,
                picture: Optional[tuple], cancel: threading.Event, title: str,
                told: Dict[str, Any], look: bool = False, chat: int = 0, secret: bool = False) -> None:
        purpose = {"screen": "image", "typed": "voice"}.get(source, source)

        def show(text: str) -> None:
            if not cancel.is_set():
                self._emit("partial", {"id": number, "text": text})

        answer = problem = None
        wiped = self.history.wiped
        try:
            answer = self._with_screen(build, purpose, show, cancel, told) if look \
                else self.answerer.ask(build, purpose, show, cancel)
        except AnswerError as error:
            problem = error
        except KeyStoreError as error:
            problem = AnswerError(error.kind, error.message, error.fix)
        except Exception:
            _log.exception("Answer failed")
            problem = AnswerError("fault", "Something went wrong while answering.", "Ask again.")
        with self._answer_lock:
            if self._running.pop(number, None) is None:
                return  # stopped, and the interface already knows
        if problem is not None:
            self._emit("failed", {"id": number, "problem": problem})
            return
        if picture:
            self.memory.add_image(*picture, answer.text, answer.own)
        else:
            self.memory.add(question, answer.text, answer.own)
        kept = wanted = self.settings.get("history.save") and not secret
        if wanted:
            try:
                self.history.add(source, title, answer.text, answer.provider, answer.seconds,
                                 wiped, answer.own, chat)
            except (sqlite3.Error, OSError) as error:  # a full disk must not cost the answer
                _log.warning("An answer could not be saved: %s", error)
                kept = False
        self._emit("answered", {"id": number, "answer": answer, "kept": kept,
                                "lost": wanted and not kept, **told})
