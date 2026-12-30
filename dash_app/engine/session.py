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
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from dash_app.core import log
from dash_app.core.keys import KeyStoreError
from dash_app.core.settings import Settings
from dash_app.engine import prompts, sources, stt
from dash_app.engine.answers import Answerer, Build
from dash_app.engine.catalog import UNDERSTANDING, needed
from dash_app.engine.embed import Embedder
from dash_app.engine.errors import AnswerError, stayed_home
from dash_app.engine.history import History, Memory
from dash_app.engine.library import Library
from dash_app.engine.question import NOISE, PERSONAL, TECHNICAL, QuestionClassifier
from dash_app.engine.sound import BLOCK, loudness
from dash_app.engine.speech import Detector, Segmenter
from dash_app.engine.transcribe import Transcriber

_log = log.get("session")
_SILENCE = np.zeros(BLOCK, np.float32)
_QUIET_SECONDS, _AUDIBLE = 8, 0.2  # when to mention that nothing is coming in
_CHECK, _GONE, _SLEPT = 3, 3, 20  # seconds between looks at the device, without a block from a microphone, and without a turn of the loop
# Only for typed questions before the question model is on this computer.
_ABOUT_YOU = re.compile(
    r"\b(yourself|have you|did you|are you|do you|would you say|(tell|describe|give) .*\btime|"
    r"your (\w+ )?(experience|background|strength|weakness|project|role|job|team|career|goal|resume|cv))",
    re.IGNORECASE)
_QUESTION_LEAD = re.compile(
    r"^\s*(what|why|how|when|where|who|which|can|could|would|should|do|does|did|is|are|was|were|"
    r"have|has|will|tell|explain|describe|walk|compare|design|difference|implement|write|build|"
    r"suppose|imagine|give)\b",
    re.IGNORECASE)
Emit = Callable[[str, Any], None]


def _heuristic_classify(text: str) -> Tuple[str, float]:
    """Lightweight fallback before the local question model is downloaded."""
    cleaned = " ".join((text or "").split())
    words = cleaned.split()
    if not words:
        return NOISE, 0.0
    if _ABOUT_YOU.search(cleaned):
        return PERSONAL, 80.0
    if "?" in cleaned or (_QUESTION_LEAD.search(cleaned) and len(words) >= 3):
        return TECHNICAL, 80.0
    return NOISE, 20.0


class Session:
    """States: off, starting, listening, hearing. Answers have their own events."""

    def __init__(self, settings: Settings, library: Library, history: History,
                 embedder: Embedder, emit: Emit) -> None:
        self.settings, self.library, self.history = settings, library, history
        self.answerer = Answerer(settings)
        self.memory = Memory(settings.get("memory.turns"), settings.get("memory.images"))
        if settings.get("memory.resume") and settings.get("history.save"):
            self.memory.resume(history, settings.get("memory.resume_minutes"),
                               settings.get("memory.since"))
        self.transcriber = Transcriber()
        self._embedder = embedder
        self._classifier: Optional[QuestionClassifier] = None
        self._sorting = threading.Lock()
        self._prewarm_lock = threading.Lock()
        self._prewarm: Optional[Dict[str, Any]] = None
        self._emit = emit
        self._blocks: "queue.Queue[np.ndarray]" = queue.Queue(maxsize=2000)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._running: Dict[int, threading.Event] = {}  # answers on their way
        self._answer_lock = threading.Lock()
        self._number = 0
        self.state = "off"
        self.make_source = sources.create  # replaced in tests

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
        self._invalidate_prewarm()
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
        """Load the models needed for the chosen speech engine."""
        if not stt.stt_needs_local_models(self.settings):
            who = self.settings.get("stt.provider")
            if not stt.stt_ready(self.settings):
                label = stt.SHORT_NAMES.get(who, who)
                if who == "other":
                    raise AnswerError("no_model", "Your speech server needs an address and model.",
                                      "Check them in Settings, Listening.")
                where = "Settings, AI account." if who in stt.SHARED_KEY_PROVIDERS else "Settings, Listening."
                raise AnswerError("no_key", f"There is no {label} key yet.", f"Add one in {where}")
            if UNDERSTANDING.ready:
                self._sorter()
            return
        model = self.settings.get("audio.model")
        if not all(item.ready for item in needed(model)):
            raise AnswerError("no_models", "The speech files are not on this computer yet.",
                              "Download them in Settings, Listening.")
        self.transcriber.load(model)
        self._sorter()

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

    def _make_segmenter(self, quiet_seconds: float = 0.6) -> Optional[Segmenter]:
        try:
            return Segmenter(Detector(), self.settings.get("audio.sensitivity"),
                             quiet_seconds=quiet_seconds)
        except Exception as error:
            _log.warning("Speech detector unavailable, using server turn detection: %s",
                         type(error).__name__)
            return None

    def _listen(self, stop: threading.Event) -> None:
        source = None
        live_stt: Optional[stt.LiveSTT] = None
        try:
            if stop.is_set():
                return
            self._set_state("starting")
            self.warm_up()
            if stop.is_set():  # stopped while the files were loading
                return
            provider = self.settings.get("stt.provider")
            if provider == "local":
                source = self._open()
                segmenter = Segmenter(Detector(), self.settings.get("audio.sensitivity"))
                if stop.is_set():
                    return
                self._set_state("listening")
                self._loop(stop, source, segmenter)
            elif provider in stt.STREAMING_PROVIDERS:
                event_q: "queue.Queue[stt.TranscriptEvent]" = queue.Queue()
                live_stt = stt.create_stream(self.settings)
                live_stt.start(event_q.put)
                if stop.is_set():
                    return
                source = self._open()
                segmenter = self._make_segmenter(quiet_seconds=0.55)
                if stop.is_set():
                    return
                self._set_state("listening")
                self._loop_stream(stop, source, segmenter, live_stt, event_q)
            else:
                event_q = queue.Queue()
                live_stt = stt.create_stream(self.settings)
                live_stt.start(event_q.put)
                if stop.is_set():
                    return
                source = self._open()
                segmenter = Segmenter(Detector(), self.settings.get("audio.sensitivity"),
                                      quiet_seconds=0.38)
                if stop.is_set():
                    return
                self._set_state("listening")
                self._loop_rest(stop, source, segmenter, live_stt, event_q)
        except (sources.AudioError, AnswerError) as problem:
            self._emit("problem", problem)
        except Exception as error:
            _log.exception("Listening stopped")
            self._emit("problem", AnswerError(
                "listening", "Dash stopped listening because of a fault.",
                f"Start again. If it keeps happening, send the log ({type(error).__name__})."))
        finally:
            self._invalidate_prewarm()
            if live_stt is not None:
                live_stt.stop()
            if source is not None:
                source.stop()
            if not stop.is_set():
                self._set_state("off")

    def _open(self) -> sources.Source:
        while not self._blocks.empty():
            self._blocks.get_nowait()
        source = self.make_source(self.settings.get("audio.source"),
                                  self.settings.get("audio.device"))
        source.start(self._receive)
        self._emit("source", source.label)
        return source

    def _check_source(self, source: sources.Source, now: float, arrived: float,
                      checked: float, before: float, reopened: float,
                      speaking: bool) -> Tuple[float, float, float, float]:
        slept, before = now - before > _SLEPT, now
        if (now - checked > _CHECK and not speaking) or slept:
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
        return arrived, checked, before, reopened

    def _loop(self, stop: threading.Event, source: sources.Source, segmenter: Segmenter) -> None:
        parts: List[str] = []
        quiet_since = arrived = before = time.monotonic()
        reopened = 0.0
        checked = started = time.monotonic()
        audible = hinted = False
        while not stop.is_set():
            try:
                blocks = [self._blocks.get(timeout=0.1)]
                arrived = time.monotonic()
            except queue.Empty:
                blocks = [_SILENCE] * 3  # Windows sends nothing at all while nothing plays
            segmenter.set_sensitivity(self.settings.get("audio.sensitivity"))  # it may just have moved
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
            self._set_state("hearing" if segmenter.speaking else "listening")
            if audio is not None:
                # Capture end-of-speech time before Whisper runs so pause timing excludes transcription lag.
                ended_at = time.monotonic()
                text = self.transcriber.text(audio, self.settings.get("audio.filter"))
                if text:
                    parts.append(text)
                    self._emit("heard", " ".join(parts))
                quiet_since = ended_at
            elif parts and now - quiet_since >= self.settings.get("question.pause"):
                self._consider(parts)
                parts = []
            arrived, checked, before, reopened = self._check_source(
                source, now, arrived, checked, before, reopened, segmenter.speaking)

    def _loop_stream(self, stop: threading.Event, source: sources.Source,
                     segmenter: Optional[Segmenter], live_stt: stt.LiveSTT,
                     event_q: "queue.Queue[stt.TranscriptEvent]") -> None:
        parts: List[str] = []
        interim = ""
        quiet_since = arrived = before = time.monotonic()
        reopened = 0.0
        checked = started = time.monotonic()
        audible = hinted = remote_speaking = False
        while not stop.is_set():
            try:
                first = self._blocks.get(timeout=0.04)
                arrived = time.monotonic()
                blocks = [first]
                while len(blocks) < 16:
                    try:
                        blocks.append(self._blocks.get_nowait())
                    except queue.Empty:
                        break
                has_audio = True
            except queue.Empty:
                blocks = [_SILENCE]
                has_audio = False
            level = loudness(blocks[0])
            self._emit("level", level)
            audible = audible or level > _AUDIBLE
            if hinted == audible and (audible or time.monotonic() - started > _QUIET_SECONDS):
                hinted = not audible
                self._emit("silent", hinted)
            if segmenter is not None:
                segmenter.set_sensitivity(self.settings.get("audio.sensitivity"))
            was_speaking = segmenter.speaking if segmenter is not None else False
            for block in blocks:
                if has_audio or segmenter is None or segmenter.speaking or was_speaking:
                    live_stt.feed(block)
                if segmenter is not None:
                    ended = segmenter.feed(block)
                    if ended is not None:
                        live_stt.flush()
            now = time.monotonic()
            speaking = segmenter.speaking if segmenter is not None else False
            if speaking or was_speaking:
                quiet_since = now
            while True:
                try:
                    event = event_q.get_nowait()
                except queue.Empty:
                    break
                if event.kind == "speech_start":
                    remote_speaking = True
                    quiet_since = now
                elif event.kind == "interim":
                    remote_speaking = True
                    interim = event.text
                    shown = " ".join([*parts, interim]).strip()
                    if shown:
                        self._emit("heard", shown)
                elif event.kind == "eager":
                    interim = event.text
                    shown = " ".join([*parts, interim]).strip()
                    if shown:
                        self._emit("heard", shown)
                        if self.settings.get("stt.eager"):
                            self._start_prewarm(shown)
                elif event.kind == "resumed":
                    remote_speaking = True
                    self._invalidate_prewarm()
                    quiet_since = now
                elif event.kind == "final":
                    remote_speaking = False
                    interim = ""
                    if event.text:
                        parts.append(event.text)
                        self._emit("heard", " ".join(parts))
                    quiet_since = now
                    if (event.turn_end and self.settings.get("stt.fast_end")
                            and self._blocks.empty() and not speaking):
                        self._consider(parts)
                        parts = []
                elif event.kind == "error" and event.error is not None:
                    raise event.error
            self._set_state("hearing" if (speaking or remote_speaking) else "listening")
            if parts and not speaking and now - quiet_since >= self.settings.get("question.pause"):
                self._consider(parts)
                parts = []
            arrived, checked, before, reopened = self._check_source(
                source, now, arrived, checked, before, reopened, speaking)

    def _loop_rest(self, stop: threading.Event, source: sources.Source,
                   segmenter: Segmenter, live_stt: stt.LiveSTT,
                   event_q: "queue.Queue[stt.TranscriptEvent]") -> None:
        parts: List[str] = []
        quiet_since = arrived = before = time.monotonic()
        reopened = 0.0
        checked = started = time.monotonic()
        audible = hinted = False
        while not stop.is_set():
            try:
                blocks = [self._blocks.get(timeout=0.05)]
                arrived = time.monotonic()
            except queue.Empty:
                blocks = [_SILENCE] * 2
            segmenter.set_sensitivity(self.settings.get("audio.sensitivity"))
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
            self._set_state("hearing" if segmenter.speaking else "listening")
            if audio is not None and hasattr(live_stt, "submit"):
                live_stt.submit(audio, self.settings.get("audio.filter"))  # type: ignore[attr-defined]
            while True:
                try:
                    event = event_q.get_nowait()
                except queue.Empty:
                    break
                if event.kind == "final" and event.text:
                    parts.append(event.text)
                    self._emit("heard", " ".join(parts))
                    quiet_since = now
                elif event.kind == "error" and event.error is not None:
                    raise event.error
            pending = getattr(live_stt, "pending", 0)
            if (parts and not segmenter.speaking and not pending
                    and now - quiet_since >= self.settings.get("question.pause")):
                self._consider(parts)
                parts = []
            arrived, checked, before, reopened = self._check_source(
                source, now, arrived, checked, before, reopened, segmenter.speaking)

    # -- speculative note pre-warming ----------------------------------------

    def _invalidate_prewarm(self) -> None:
        with self._prewarm_lock:
            self._prewarm = None

    def _start_prewarm(self, text: str) -> None:
        key = " ".join(text.split()).lower()
        if not key:
            return
        use_docs = bool(self.settings.get("documents.use"))
        with self._prewarm_lock:
            if self._prewarm and self._prewarm["key"] == key and self._prewarm["use_docs"] == use_docs:
                return
            entry: Dict[str, Any] = {
                "key": key,
                "use_docs": use_docs,
                "done": threading.Event(),
                "personal": False,
                "passages": [],
                "used": [],
                "unread": False,
                "stranger": False,
            }
            self._prewarm = entry

        def work() -> None:
            try:
                sorter = self._classifier or self._sorter()
                if sorter is not None:
                    personal = sorter.classify(text[:600])[0] == PERSONAL
                else:
                    personal = _heuristic_classify(text[:600])[0] == PERSONAL
                passages: List[str] = []
                used: List[str] = []
                unread = False
                if use_docs:
                    count = self.settings.get("documents.passages")
                    try:
                        found = personal and self.library.find(text, count + 2, "resume") \
                            or self.library.find(text, count)
                        passages = [passage for passage, _name in found]
                        used = list(dict.fromkeys(name for _passage, name in found))
                    except Exception:
                        unread = bool(self._documents())
                stranger = bool(personal and not passages and not unread
                                and not self.settings.get("profile.about").strip())
                with self._prewarm_lock:
                    if self._prewarm is entry:
                        entry.update(personal=personal, passages=passages, used=used,
                                     unread=unread, stranger=stranger)
            finally:
                entry["done"].set()

        threading.Thread(target=work, name="prewarm", daemon=True).start()

    def _consume_prewarm(self, text: str) -> Optional[Dict[str, Any]]:
        key = " ".join(text.split()).lower()
        use_docs = bool(self.settings.get("documents.use"))
        with self._prewarm_lock:
            entry = self._prewarm
            if entry is None:
                return None
            if entry["key"] != key or entry["use_docs"] != use_docs:
                self._prewarm = None
                return None
            self._prewarm = None
        if entry["done"].wait(timeout=0.05):
            return entry
        return None

    # -- questions -----------------------------------------------------------

    def _classify_text(self, text: str) -> Tuple[str, float]:
        sorter = self._classifier or self._sorter()
        if sorter is not None:
            return sorter.classify(text)
        return _heuristic_classify(text)

    def _find_question(self, parts: List[str]) -> tuple:
        """The question in what was heard, leaving out any chatter before it."""
        for start in range(len(parts)):
            text = " ".join(parts[start:])
            kind, confidence = self._classify_text(text)
            if kind != NOISE and confidence >= self.settings.get("question.confidence"):
                return text, kind
        return " ".join(parts), NOISE

    def _consider(self, parts: List[str]) -> None:
        text, kind = self._find_question(parts)
        if kind == NOISE:
            self._invalidate_prewarm()
            self._emit("ignored", text)
        elif not self.settings.get("answer.auto"):
            self._emit("waiting", text)
        else:
            self.ask(text, personal=kind == PERSONAL)

    def ask(self, text: str, personal: Optional[bool] = None, source: str = "voice",
            after: Optional[Tuple[str, str]] = None, about: str = "", stayed: bool = False,
            title: str = "") -> None:
        """Answer in the background. `after` is the question and answer this one follows up on.

        `about` is the question that began it, and `title` what the history calls this one.
        `stayed` means that no company has seen `after`, so none may get it now.
        """
        told: Dict[str, Any] = {}
        self._run(source, text, lambda own: self._question(text, personal, after, stayed, own, told),
                  title=title, about=about, told=told)

    def ask_selection(self, text: str) -> None:
        get = self.settings.get
        self._run("text", text, lambda own: prompts.selection(
            text, about=get("profile.about") if self._about_the_person(text) else "",
            history=self.memory.messages(own=own), length=get("answer.length"), style=get("answer.style")))

    def ask_image(self, mime: str, data: str) -> int:
        return self._run("screen", "Screenshot", lambda own: prompts.image(
            mime, data, history=self.memory.messages(images=True, own=own),
            length=self.settings.get("answer.length"), style=self.settings.get("answer.style")),
            picture=(mime, data))

    def _about_the_person(self, text: str) -> bool:
        try:
            sorter = self._sorter()
            if sorter:
                return sorter.classify(text[:600])[0] == PERSONAL
        except Exception as error:  # a damaged file on this computer is no reason not to answer
            _log.warning("The question could not be sorted: %s", type(error).__name__)
        return bool(_ABOUT_YOU.search(text[:600]))

    def _question(self, text: str, personal: Optional[bool],
                  after: Optional[Tuple[str, str]] = None, stayed: bool = False,
                  own: bool = False, told: Optional[Dict[str, Any]] = None) -> list:
        """`told` receives what went along: the names of the documents, or that nothing is known."""
        if after and stayed and not own:
            raise stayed_home()
        get = self.settings.get
        warm = None if after else self._consume_prewarm(text)
        if warm is not None:
            if personal is None:
                personal = warm["personal"]
            passages = list(warm["passages"])
            if told is not None:
                if warm["used"]:
                    told["used"] = list(warm["used"])
                if warm["unread"]:
                    told["unread"] = True
                told["stranger"] = warm["stranger"]
            return prompts.question(
                text, personal=personal, passages=passages, about=get("profile.about"),
                goal=get("profile.goal"), history=self.memory.messages(last=after, own=own),
                style=get("answer.style"), length=get("answer.length"))
        if personal is None:
            personal = self._about_the_person(text)
        passages = []
        if get("documents.use"):
            count = get("documents.passages")
            try:
                found = personal and self.library.find(text, count + 2, "resume") \
                    or self.library.find(text, count)
                passages = [passage for passage, _name in found]
                if told is not None:
                    told["used"] = list(dict.fromkeys(name for _passage, name in found))
            except Exception as error:  # busy or damaged: an answer without them beats none
                _log.warning("The documents could not be searched: %s", type(error).__name__)
                if told is not None:
                    told["unread"] = bool(self._documents())
        if told is not None:
            told["stranger"] = bool(personal and not passages and not told.get("unread")
                                    and not get("profile.about").strip())
        return prompts.question(
            text, personal=personal, passages=passages, about=get("profile.about"),
            goal=get("profile.goal"), history=self.memory.messages(last=after, own=own),
            style=get("answer.style"), length=get("answer.length"))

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
        self.settings.set("memory.since", time.time())

    def _run(self, source: str, question: str, build: Build,
             picture: Optional[tuple] = None, title: str = "", about: str = "",
             told: Optional[Dict[str, Any]] = None) -> int:
        with self._answer_lock:
            self._number += 1
            number = self._number
            cancel = self._running[number] = threading.Event()
        self._emit("asked", {"id": number, "question": question, "source": source,
                             "about": about})
        threading.Thread(target=self._answer, name=f"answer-{number}", daemon=True,
                         args=(number, source, question, build, picture, cancel, title or question,
                               {} if told is None else told)).start()
        return number

    def _answer(self, number: int, source: str, question: str, build: Build,
                picture: Optional[tuple], cancel: threading.Event, title: str,
                told: Dict[str, Any]) -> None:
        purpose = {"screen": "image", "typed": "voice"}.get(source, source)

        def show(text: str) -> None:
            if not cancel.is_set():
                self._emit("partial", {"id": number, "text": text})

        answer = problem = None
        wiped = self.history.wiped
        try:
            answer = self.answerer.ask(build, purpose, show, cancel)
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
        kept = wanted = self.settings.get("history.save")
        if wanted:
            try:
                self.history.add(source, title, answer.text, answer.provider, answer.seconds,
                                 wiped, answer.own)
            except (sqlite3.Error, OSError) as error:  # a full disk must not cost the answer
                _log.warning("An answer could not be saved: %s", error)
                kept = False
        self._emit("answered", {"id": number, "answer": answer, "kept": kept,
                                "lost": wanted and not kept, **told})
