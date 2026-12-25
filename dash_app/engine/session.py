"""Listening from start to stop: sound in, answers out.

Threads
- the sound card thread only puts blocks in a queue;
- the listener thread finds utterances and writes them down;
- each question is answered on its own thread, so listening never pauses.

Everything the interface needs to know arrives through one callback, `emit`.
"""

from __future__ import annotations

import queue
import threading
import time
from typing import Any, Callable, List, Optional

import numpy as np

from dash_app.core import log
from dash_app.core.settings import Settings
from dash_app.engine import prompts, sources
from dash_app.engine.answers import Answerer
from dash_app.engine.catalog import needed
from dash_app.engine.embed import Embedder
from dash_app.engine.errors import AnswerError
from dash_app.engine.history import History, Memory
from dash_app.engine.library import Library
from dash_app.engine.question import NOISE, PERSONAL, QuestionClassifier
from dash_app.engine.sound import BLOCK, loudness
from dash_app.engine.speech import Detector, Segmenter
from dash_app.engine.transcribe import Transcriber

_log = log.get("session")
_SILENCE = np.zeros(BLOCK, np.float32)
Emit = Callable[[str, Any], None]


class Session:
    """States: off, starting, listening, hearing. Answers have their own events."""

    def __init__(self, settings: Settings, library: Library, history: History,
                 embedder: Embedder, emit: Emit) -> None:
        self.settings, self.library, self.history = settings, library, history
        self.answerer = Answerer(settings)
        self.memory = Memory(settings.get("memory.turns"), settings.get("memory.images"))
        if settings.get("memory.resume") and settings.get("history.save"):
            self.memory.resume(history, settings.get("memory.resume_minutes"))
        self.transcriber = Transcriber()
        self._embedder = embedder
        self._classifier: Optional[QuestionClassifier] = None
        self._emit = emit
        self._blocks: "queue.Queue[np.ndarray]" = queue.Queue(maxsize=2000)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._answer_cancel = threading.Event()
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
        thread, self._thread = self._thread, None
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=4)
        self._set_state("off")

    def _set_state(self, state: str) -> None:
        if state != self.state:
            self.state = state
            self._emit("state", state)

    def warm_up(self) -> None:
        """Load the models, so the first question is not the slow one."""
        model = self.settings.get("audio.model")
        if not all(item.ready for item in needed(model)):
            raise AnswerError("no_models", "The speech files are not on this computer yet.",
                              "Download them in Settings, Listening.")
        self.transcriber.load(model)
        self._embedder.load()
        if self._classifier is None:
            self._classifier = QuestionClassifier(self._embedder)

    def _receive(self, block: np.ndarray) -> None:
        try:
            self._blocks.put_nowait(block)
        except queue.Full:  # over a minute behind: drop the oldest sound
            self._blocks.get_nowait()

    def _listen(self, stop: threading.Event) -> None:
        source = None
        try:
            self._set_state("starting")
            self.warm_up()
            source = self._open()
            segmenter = Segmenter(Detector(), self.settings.get("audio.sensitivity"))
            self._set_state("listening")
            self._loop(stop, source, segmenter)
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

    def _loop(self, stop: threading.Event, source: sources.Source, segmenter: Segmenter) -> None:
        parts: List[str] = []
        quiet_since = time.monotonic()
        checked = time.monotonic()
        while not stop.is_set():
            try:
                blocks = [self._blocks.get(timeout=0.1)]
            except queue.Empty:
                blocks = [_SILENCE] * 3  # Windows sends nothing at all while nothing plays
            self._emit("level", loudness(blocks[0]))
            was_speaking = segmenter.speaking
            audio = None
            for block in blocks:
                audio = segmenter.feed(block) if audio is None else audio
            now = time.monotonic()
            if segmenter.speaking or was_speaking:
                quiet_since = now
            self._set_state("hearing" if segmenter.speaking else "listening")
            if audio is not None:
                text = self.transcriber.text(audio, self.settings.get("audio.filter"))
                if text:
                    parts.append(text)
                    self._emit("heard", " ".join(parts))
                quiet_since = time.monotonic()
            elif parts and now - quiet_since >= self.settings.get("question.pause"):
                self._consider(parts)
                parts = []
            if now - checked > 3 and not segmenter.speaking:
                checked = now
                if source.moved():
                    source.stop()
                    source.start(self._receive)
                    self._emit("source", source.label)

    # -- questions -----------------------------------------------------------

    def _find_question(self, parts: List[str]) -> tuple:
        """The question in what was heard, leaving out any chatter before it."""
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

    def ask(self, text: str, personal: Optional[bool] = None, source: str = "voice") -> None:
        """Answer a question in the background."""
        self._run(source, text, lambda: self._question(text, personal))

    def ask_selection(self, text: str) -> None:
        get = self.settings.get
        self._run("text", text, lambda: prompts.selection(
            text, about=get("profile.about"), history=self.memory.messages(),
            length=get("answer.length")))

    def ask_image(self, mime: str, data: str) -> None:
        get = self.settings.get
        self._run("screen", "Screenshot", lambda: prompts.image(
            mime, data, about=get("profile.about"), history=self.memory.messages(images=True),
            length=get("answer.length")), picture=(mime, data))

    def _question(self, text: str, personal: Optional[bool]) -> list:
        get = self.settings.get
        if personal is None:
            personal = (self._classifier is not None
                        and self._classifier.classify(text)[0] == PERSONAL)
        passages: List[str] = []
        if get("documents.use"):
            count = get("documents.passages")
            passages = self.library.search(text, count + 2, "resume") if personal \
                else self.library.search(text, count)
        return prompts.question(
            text, personal=personal, passages=passages, about=get("profile.about"),
            goal=get("profile.goal"), history=self.memory.messages(), style=get("answer.style"), length=get("answer.length"))

    def cancel_answer(self) -> None:
        self._answer_cancel.set()

    def _run(self, source: str, question: str, build: Callable[[], list],
             picture: Optional[tuple] = None) -> None:
        with self._answer_lock:
            self._number += 1
            number = self._number
            cancel = self._answer_cancel = threading.Event()
        self._emit("asked", {"id": number, "question": question, "source": source})
        threading.Thread(target=self._answer, name=f"answer-{number}", daemon=True,
                         args=(number, source, question, build, picture, cancel)).start()

    def _answer(self, number: int, source: str, question: str, build: Callable[[], list],
                picture: Optional[tuple], cancel: threading.Event) -> None:
        purpose = {"screen": "image", "typed": "voice"}.get(source, source)
        try:
            answer = self.answerer.ask(
                build(), purpose,
                lambda text: self._emit("partial", {"id": number, "text": text}), cancel)
        except AnswerError as problem:
            self._emit("failed", {"id": number, "problem": problem})
            return
        except Exception:
            _log.exception("Answer failed")
            self._emit("failed", {"id": number, "problem": AnswerError(
                "fault", "Something went wrong while answering.", "Ask again.")})
            return
        if cancel.is_set() or not answer.text:
            self._emit("cancelled", number)
            return
        if picture:
            self.memory.add_image(*picture, answer.text)
        else:
            self.memory.add(question, answer.text)
        if self.settings.get("history.save"):
            self.history.add(source, question, answer.text, answer.provider, answer.seconds)
        self._emit("answered", {"id": number, "answer": answer})
