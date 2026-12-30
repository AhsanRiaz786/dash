"""Practice questions, and the sound check, as the interface sees them."""

from __future__ import annotations

import sqlite3
import threading
import time
from typing import Any, Callable, Dict, List

from PySide6.QtCore import Property, QTimer, Signal, Slot

from dash_app.core import log
from dash_app.engine import practice, prompts, sources, stt
from dash_app.engine.catalog import needed
from dash_app.engine.errors import AnswerError
from dash_app.engine.recorder import LONGEST_MINUTES, Recorder
from dash_app.engine.session import Session
from dash_app.ui.bridge.base import Bridge, problem

_log = log.get("coach")


def _smooth(before: float, now: float) -> float:
    return now if now > before else max(now, before * 0.82)


def _when(moment: float) -> str:
    """A day in words: Today, Yesterday, or 3 May."""
    then, today = time.localtime(moment), time.localtime()
    if then[:3] == today[:3]:
        return "Today"
    if then[:3] == time.localtime(time.time() - 86_400)[:3]:
        return "Yesterday"
    return f"{then.tm_mday} {time.strftime('%B' if then.tm_year == today.tm_year else '%B %Y', then)}"


class Coach(Bridge):
    """Phases: ready, opening, recording, writing, thinking, feedback, and summary after a mock interview."""

    changed = Signal()
    level_changed = Signal()
    kept = Signal()          # an answer went into the history
    unsaved = Signal(str)    # or could not, in words to show
    told = Signal(str)       # something good happened out of sight, in words to show
    left = Signal()          # a question was left with an answer in its box

    def __init__(self, session: Session) -> None:
        super().__init__()
        self._session = session
        self._forgotten = 0  # how often everything was deleted, so nothing older comes back
        self._watch = QTimer(self, interval=1000)
        self._watch.timeout.connect(self._listen_for_it)
        self._own = practice.Own()
        self._deck = practice.Deck(self._own)
        self._making = False
        self._mock: List[Dict[str, Any]] = []
        self._ahead: List[practice.Question] = []  # the rest of a mock interview
        self._mock_size, self._dealt = 0, time.monotonic()
        self._records: Dict[int, Dict[str, Any]] = {}  # where its answers stand in the history
        self._recorder, self._line = Recorder(), threading.Lock()
        self._live_stt: Any = None
        self._stream_base = ""
        self._stream_parts: List[str] = []
        self._stream_interim = ""
        self._stream_done = threading.Event()
        self._stream_error: Any = None
        self._opened = 0  # how often a microphone was asked for
        self._phase = "ready"
        self._topic = session.settings.get("practice.topic")
        if self._topic not in ("", *self._deck.topics):
            self._topic = ""
        self._question = self._deck.next(self._topic)
        self._answer, self._feedback = "", {}
        self._problem: Any = None
        self._level = 0.0
        self._round = 0
        self._done = 0
        self._earlier: List[Dict[str, str]] = []  # answers to this question from other days
        self._drafts: Dict[str, str] = {}   # answers that were typed and not handed in, by their question
        self._before: Any = None            # the last question that was left like that
        self._saving = threading.Lock()
        self._record: Dict[str, Any] = {}   # where this answer stands in the history
        self.make_microphone = lambda: sources.create(
            "device" if session.settings.get("audio.source") == "device" else "mic",
            session.settings.get("audio.device"))

    @Property("QVariant", constant=True)
    def topics(self) -> List[str]:
        return self._deck.topics

    @Property(str, notify=changed)
    def topic(self) -> str:
        return self._topic

    @Property("QVariant", notify=changed)
    def question(self) -> Dict[str, str]:
        return {"topic": self._question.topic, "text": self._question.text,
                "cover": self._question.listen_for}

    @Property("QVariant", notify=changed)
    def own(self) -> List[Dict[str, str]]:
        """Questions the person added."""
        return [{"text": q.text, "cover": q.listen_for} for q in self._own.questions]

    @Property(bool, notify=changed)
    def own_busy(self) -> bool:
        """Another program keeps Dash from reading the person's questions."""
        return self._own.unread

    def broken(self) -> bool:
        """The own questions are not read, or not saved."""
        return self._own.unread or self._own.unsaved

    def mend(self) -> bool:
        """Try the file of the own questions again."""
        return self._own.mend()

    def mended(self) -> None:
        self._deck.shuffle()
        self.changed.emit()

    @Property(bool, notify=changed)
    def making(self) -> bool:
        return self._making

    @Property(bool, notify=changed)
    def mock(self) -> bool:
        """A mock interview is going on: questions in a row, feedback at the end."""
        return self._mock_size > 0

    @Property(int, notify=changed)
    def mock_size(self) -> int:
        return self._mock_size

    @Property("QVariant", notify=changed)
    def mock_answers(self) -> List[Dict[str, Any]]:
        return self._mock

    @Property("QVariant", notify=changed)
    def earlier(self) -> List[Dict[str, str]]:
        """What the person answered to this question before, with what the coach said about it."""
        return self._earlier

    def look_back(self) -> None:
        """Read the earlier answers away from the window, because the file may be busy."""
        question = self._question.text

        def work() -> List[Dict[str, str]]:
            try:
                found = self._session.history.attempts(question)
            except sqlite3.Error:
                return []
            return [{"when": _when(one.asked), **practice.recall(one.answer)} for one in found]

        def show(found: List[Dict[str, str]]) -> None:
            if question == self._question.text and found != self._earlier:
                self._earlier = found
                self.changed.emit()

        self.run(work, show)

    @Property(str, notify=changed)
    def phase(self) -> str:
        return self._phase

    @Property(str, notify=changed)
    def answer(self) -> str:
        return self._answer

    @Property("QVariant", notify=changed)
    def feedback(self) -> Dict[str, str]:
        return self._feedback

    @Property("QVariant", notify=changed)
    def problem(self) -> Any:
        return self._problem

    @Property(int, notify=changed)
    def done(self) -> int:
        """Answers given since Dash was opened."""
        return self._done

    @Property(float, notify=level_changed)
    def level(self) -> float:
        return self._level

    def _set(self, phase: str, trouble: Any = None) -> None:
        self._phase, self._problem = phase, trouble
        self.changed.emit()

    # -- the person's own questions --------------------------------------------------

    @Slot(str, result=int)
    def add_own(self, text: str) -> int:
        added = self._own.add(practice.read_questions(text))
        self._changed_own()
        return added

    def _changed_own(self) -> None:
        self._deck.shuffle()
        if self._own.unsaved:
            self.unsaved.emit("Your questions can't be saved right now. Dash keeps trying until you close it.")
        self.changed.emit()

    @Slot(int)
    def remove_own(self, index: int) -> None:
        self._own.remove(index)
        if self._topic == practice.OWN and not self._own.questions:
            self._topic = ""
        self._changed_own()

    @Slot(result=bool)
    def forget(self) -> bool:
        """Delete the person's own questions and what is on the page. False when the file stays."""
        self._forgotten += 1
        self._answer, self._drafts, self._before = "", {}, None
        self._making = False
        gone = self._own.clear()
        self._deck.shuffle()
        if self._topic == practice.OWN:
            self._topic = ""
        self.leave_mock()
        self._drafts, self._before = {}, None
        return gone

    @Slot(str)
    def make_own(self, goal: str) -> None:
        """Turn a job description or a topic into questions."""
        if not goal.strip() or self._making:
            return
        self._making, self._problem = True, None
        self._session.settings.set("profile.goal", goal)
        self.changed.emit()
        forgotten = self._forgotten

        def work() -> List[practice.Question]:
            answer = self._session.answerer.ask(prompts.questions(goal), "practice", lambda _t: None)
            found = practice.read_questions(answer.text)
            if not found:
                raise AnswerError("empty", "No questions came back.", "Try again, or add your own.")
            return found

        def made(found: List[practice.Question]) -> None:
            if forgotten != self._forgotten:
                return
            self._making = False
            self._own.add(found)
            self._changed_own()
            if idle():
                self.pick(practice.OWN)
            else:  # nobody loses the question in front of them
                self.told.emit("Your new questions are ready under Your questions")

        def failed(error: Exception) -> None:
            if forgotten != self._forgotten:
                return
            self._making = False
            if idle():
                self._set("ready", problem(error))
            else:
                self.changed.emit()
                self.unsaved.emit("No questions were written. Try again when you are done here.")

        def idle() -> bool:
            return not self._mock_size and self._phase in ("ready", "feedback") and not (
                self._phase == "ready" and self._answer.strip())

        self.run(work, made, failed)

    # -- a mock interview -------------------------------------------------------------

    @Slot(int)
    def start_mock(self, size: int) -> None:
        self._ahead = self._deck.deal(self._topic, max(1, size))
        self._mock, self._mock_size, self._records = [], len(self._ahead), {}
        self.next()

    @Slot()
    def leave_mock(self) -> None:
        self._mock, self._mock_size, self._ahead, self._records = [], 0, [], {}
        self.next()

    def _hand_in(self) -> None:
        """Ask for feedback in the background and carry on with the next question."""
        entry = {"question": self._question.text, "answer": self._answer, "status": "reading",
                 "seconds": round(time.monotonic() - self._dealt), "worked": "", "improve": "",
                 "try": "", "problem": None, "kept": False}
        self._mock = [*self._mock, entry]
        self._answer = ""  # it is handed in, so it never comes back as something unfinished
        record = self._records[len(self._mock) - 1] = {}
        self._keep(record, entry["question"], entry["answer"], entry=entry)
        self._ask_for_feedback(entry, record)
        self._go_on()

    def _ask_for_feedback(self, entry: Dict[str, Any], record: Dict[str, Any]) -> None:
        def ended(answer: Any) -> None:
            entry.update(practice.feedback(answer.text), status="done")
            self._done += 1
            self.changed.emit()
            self._keep(record, entry["question"], entry["answer"], answer, entry)

        def failed(error: Exception) -> None:
            entry.update(status="failed", problem=problem(error))
            self.changed.emit()

        entry["status"] = "reading"
        self._feedback_for(entry["question"], entry["answer"], lambda _text: None, ended, failed)

    @Slot()
    def skip(self) -> None:
        """Go on without an answer. Nothing is sent."""
        if self._mock_size:
            self._mock = [*self._mock, {"question": self._question.text, "answer": "",
                                        "status": "skipped", "seconds": 0, "problem": None, "kept": False}]
            self._go_on()

    def _go_on(self) -> None:
        if len(self._mock) >= self._mock_size:
            self._round += 1
            self._set("summary")
        else:
            self.next()

    @Slot(int)
    def read_again(self, index: int) -> None:
        self._ask_for_feedback(self._mock[index], self._records.setdefault(index, {}))
        self.changed.emit()

    # -- one question at a time ---------------------------------------------------------

    @Slot(str)
    def pick(self, topic: str) -> None:
        self._topic = topic
        if topic != practice.OWN:
            self._session.settings.set("practice.topic", topic)
        self.next()

    @Slot()
    def next(self) -> None:
        self._show(self._ahead.pop(0) if self._ahead else self._deck.next(self._topic))

    def _show(self, question: practice.Question) -> None:
        unsent = self._answer if self._phase == "ready" and self._answer.strip() else ""
        moved = question != self._question
        if unsent:
            self._drafts[self._question.text] = unsent
            if moved:
                self._before = (self._topic, self._question)
        self._round += 1
        if self._recorder.on:
            self.run(self._recorder.stop)
        self._question = question
        # An interview asks as if for the first time. What was begun before waits for the practice after it.
        self._answer, self._feedback = "" if self._mock_size else self._drafts.pop(question.text, ""), {}
        self._earlier = []
        self._dealt, self._record = time.monotonic(), {}
        self._set("ready")
        self.look_back()
        if unsent and moved and not self._mock_size:
            self.left.emit()

    @Slot()
    def back(self) -> None:
        """To the question that was left with an answer in its box."""
        if self._before and not self._mock_size:
            (_topic, question), self._before = self._before, None
            self._show(question)

    @Slot()
    def again(self) -> None:
        self._round += 1
        self._answer, self._feedback, self._record = "", {}, {}
        self._set("ready")
        self.look_back()

    @Slot(str, result=bool)
    def ask(self, text: str) -> bool:
        """Put this question on the card once more. Not in the middle of an interview or an answer."""
        if self._mock_size or self._phase not in ("ready", "feedback"):
            return False
        self._show(self._deck.find(text))
        return True

    def _listen_for_it(self) -> None:
        """Somebody may pull the microphone out in the middle of an answer."""
        if self._phase != "recording":
            self._watch.stop()
        elif self._recorder.lost:
            self._write_down({"title": "The microphone stopped.", "kind": "audio",
                              "fix": "What you said before that is written down. "
                                     "Connect it again and press Record more."})

    def _heard(self, level: float) -> None:
        self._level = _smooth(self._level, level)
        self.level_changed.emit()
        if self._recorder.full and self._phase == "recording":
            self._write_down({"title": f"Dash records {LONGEST_MINUTES} minutes at a time.",
                              "fix": "Everything you said is written down. Press Record more to go on.",
                              "kind": "info"})

    @Slot(result=int)
    def spent(self) -> int:
        """Seconds since this question was asked."""
        return round(time.monotonic() - self._dealt)

    @Slot(str)
    def draft(self, text: str) -> None:
        """What is in the box, kept while the person looks at another page."""
        if self._phase == "ready":
            self._answer = text

    def _stop_stream(self) -> None:
        live_stt, self._live_stt = self._live_stt, None
        if live_stt is not None:
            live_stt.stop()

    def _stream_text(self) -> str:
        return " ".join([*self._stream_parts, self._stream_interim]).strip()

    def _show_stream(self, _unused: Any = None) -> None:
        if self._phase == "recording" and self._live_stt is not None:
            spoken = self._stream_text()
            self._answer = f"{self._stream_base} {spoken}".strip() if spoken else self._stream_base
            self.changed.emit()

    def _on_stream_event(self, current: int, turn: int, event: stt.TranscriptEvent) -> None:
        if current != self._round or turn != self._opened or self._live_stt is None:
            return
        if event.kind in ("interim", "eager") and event.text:
            self._stream_interim = event.text
            self.later(self._show_stream)
        elif event.kind == "final":
            self._stream_interim = ""
            if event.text:
                self._stream_parts.append(event.text)
            self._stream_done.set()
            self.later(self._show_stream)
        elif event.kind == "error" and event.error is not None:
            self._stream_error = event.error
            self._stream_done.set()

    @Slot()
    def drop(self) -> None:
        """Leave a recording without using it. What was typed stays."""
        if self._phase in ("opening", "recording"):
            self._opened += 1
            live_stt, self._live_stt = self._live_stt, None
            base = self._stream_base
            def stop_all() -> None:
                if live_stt is not None:
                    live_stt.stop()
                self._recorder.stop()
            self.run(stop_all)
            if live_stt is not None:
                self._answer = base
            self._set("ready")

    @Slot()
    def finish(self) -> None:
        """The person looks elsewhere: let go of the microphone and keep what was said."""
        if self._phase == "recording":
            self._write_down()
        else:
            self.drop()

    @Slot()
    def record(self) -> None:
        """Start recording, or stop and add what was said to the answer."""
        if self._recorder.on:
            self._write_down()
            return
        settings = self._session.settings
        if stt.stt_needs_local_models(settings):
            if not all(model.ready for model in needed(settings.get("audio.model"))):
                self._set("ready", {"title": "Recording needs the speech files first.",
                                    "fix": "One download, once. You can type your answer meanwhile.",
                                    "kind": "no_models"})
                return
        elif not stt.stt_ready(settings):
            who = settings.get("stt.provider")
            label = stt.SHORT_NAMES.get(who, who)
            if who == "other":
                self._set("ready", {"title": "Your speech server needs an address and model.",
                                    "fix": "Check them in Settings, Listening. You can type your answer meanwhile.",
                                    "kind": "no_model"})
            else:
                where = "Settings, AI account." if who in stt.SHARED_KEY_PROVIDERS else "Settings, Listening."
                self._set("ready", {"title": f"There is no {label} key yet.",
                                    "fix": f"Add one in {where} You can type your answer meanwhile.",
                                    "kind": "no_key"})
            return
        self._opened += 1
        turn, current = self._opened, self._round
        self._stream_base = self._answer
        self._stream_parts = []
        self._stream_interim = ""
        self._stream_error = None
        self._stream_done = threading.Event()
        self._set("opening")

        def wanted() -> bool:
            return turn == self._opened and current == self._round and self._phase == "opening"

        streaming = settings.get("stt.provider") in stt.STREAMING_PROVIDERS

        def work() -> bool:
            with self._line:  # a slow device from before may still be on its way
                if not wanted():
                    return False
                live_stt = None
                if streaming:
                    live_stt = stt.create_stream(settings)
                    live_stt.start(lambda event: self._on_stream_event(current, turn, event))
                    self._live_stt = live_stt
                try:
                    if not wanted():
                        if live_stt is not None:
                            self._stop_stream()
                        return False
                    self._recorder.start(
                        self.make_microphone(),
                        lambda level: self.later(self._heard, level),
                        on_block=live_stt.feed if live_stt is not None else None,
                    )
                except Exception:
                    if live_stt is not None:
                        self._stop_stream()
                    raise
                return True

        def started(on: bool) -> None:
            if on and wanted():
                self._set("recording")
                self._watch.start()
            elif on:
                self.run(lambda: (self._stop_stream(), self._recorder.stop()))

        self.run(work, started, lambda error: self._set("ready", problem(error)) if wanted() else None)

    def _write_down(self, note: Any = None) -> None:
        current = self._round
        settings = self._session.settings
        live_stt, self._live_stt = self._live_stt, None
        used_stream = live_stt is not None
        base = self._stream_base
        self._set("writing")

        def work() -> str:
            audio = self._recorder.stop()
            if live_stt is not None:
                self._stream_done.clear()
                try:
                    live_stt.flush()
                    self._stream_done.wait(timeout=0.6)
                finally:
                    live_stt.stop()
                text = self._stream_text()
                if not text and len(audio):
                    try:
                        text = stt.transcribe_clip(settings, audio, 20)
                    except Exception:
                        if self._stream_error is not None:
                            raise self._stream_error
                        raise
            elif stt.stt_needs_local_models(settings):
                self._session.warm_up()
                text = self._session.transcriber.text(audio, 20) if len(audio) else ""
            else:
                self._session.warm_up()
                text = stt.transcribe_clip(settings, audio, 20) if len(audio) else ""
            if not text and (note or {}).get("kind") == "audio":
                raise AnswerError("audio", note["title"], "Connect it again, or type your answer.")
            if not text:
                raise AnswerError("quiet", "Dash didn't catch that.",
                                  "Speak a little closer to the microphone, or type your answer.")
            return text

        def wrote(text: str) -> None:
            if current == self._round:
                prior = base if used_stream else self._answer
                self._answer = f"{prior} {text}".strip()
                self._set("ready", note)

        def failed(error: Exception) -> None:
            if current == self._round:
                if used_stream:
                    self._answer = base
                self._set("ready", problem(error))

        self.run(work, wrote, failed)

    @Slot(str)
    def submit(self, answer: str) -> None:
        if self._phase != "ready":  # a second press never sends the same answer again
            return
        self._answer = answer.strip()
        if not self._answer:
            return
        if self._mock_size:
            self._hand_in()
            return
        current, question, said, record = self._round, self._question, self._answer, self._record
        self._keep(record, question.text, said)
        self._set("thinking")

        def show(text: str) -> None:
            if current == self._round:
                self._feedback = practice.feedback(text)
                self.changed.emit()

        def ended(answer: Any) -> None:
            self._keep(record, question.text, said, answer)
            if current != self._round:
                return
            self._done += 1
            show(answer.text)
            self._set("feedback")

        self._feedback_for(
            question.text, self._answer, show, ended,
            lambda error: self._set("ready", problem(error)) if current == self._round else None)

    def _feedback_for(self, question: str, answer: str, show: Callable[[str], None],
                      ended: Callable[[Any], None], failed: Callable[[Exception], None]) -> None:
        goal = self._session.settings.get("profile.goal")
        self.run(lambda: self._session.answerer.ask(
            prompts.practice(question, answer, goal), "practice",
            lambda text: self.later(show, text)), ended, failed)

    def _keep(self, record: Dict[str, Any], question: str, said: str, answer: Any = None,
              entry: Any = None) -> None:
        """Into the history: what was said at once, and the feedback as soon as it is there.

        Off this thread, because the file may be busy. The page shows both either way."""
        if not self._session.settings.get("history.save"):
            return
        wiped = record.setdefault("wiped", self._session.history.wiped)
        text = practice.record(said, answer.text if answer else "")
        by, seconds = (answer.provider, answer.seconds) if answer else ("", 0.0)

        def work() -> None:
            with self._saving:  # the feedback may be faster than a busy file
                if record.get("done") and not answer:
                    return
                if record.get("id"):
                    self._session.history.complete(record["id"], record["text"], text, by, seconds)
                else:
                    record["id"] = self._session.history.add("practice", question, text, by, seconds, wiped)
                record.update(text=text, done=bool(answer))

        def saved(_value: Any) -> None:
            if entry is not None:
                entry["kept"] = True
                self.changed.emit()
            self.kept.emit()

        def failed(error: Exception) -> None:
            _log.warning("Practice could not be saved: %s", error)
            if answer or entry is not None:
                self.unsaved.emit("This answer could not be saved in History")

        self.run(work, saved, failed)


SILENT_FOR = 7      # seconds before the sound check says that it heard nothing


class SoundCheck(Bridge):
    """A level meter for choosing where to listen, without transcribing anything."""

    changed = Signal()
    level_changed = Signal()

    def __init__(self, settings) -> None:
        super().__init__()
        self._settings = settings
        self._recorder = Recorder()
        self._on, self._turn, self._line = False, 0, threading.Lock()
        self._label, self._level, self._heard, self._problem = "", 0.0, False, None
        self._silent = 0            # seconds without a sound since the check began
        self._watch = QTimer(self, interval=1000)
        self._watch.timeout.connect(self._still_there)

    @Property(bool, notify=changed)
    def on(self) -> bool:
        return self._on

    @Property(str, notify=changed)
    def label(self) -> str:
        return self._label

    @Property(bool, notify=changed)
    def heard(self) -> bool:
        """Something louder than background noise arrived."""
        return self._heard

    @Property(bool, notify=changed)
    def quiet(self) -> bool:
        """It has listened for a while and nothing arrived."""
        return self._on and not self._heard and self._silent >= SILENT_FOR

    @Property(float, notify=level_changed)
    def level(self) -> float:
        return self._level

    @Property("QVariant", notify=changed)
    def problem(self) -> Any:
        return self._problem

    def _moved(self, level: float) -> None:
        if not self._on:
            return
        self._level = _smooth(self._level, level)
        self.level_changed.emit()
        if level > 0.35 and not self._heard:
            self._heard = True
            self.changed.emit()

    def _still_there(self) -> None:
        """Somebody may pull the microphone out while the level is on the screen."""
        if self._on and not self._heard:
            self._silent += 1
            if self._silent == SILENT_FOR:
                self.changed.emit()
        if self._on and self._recorder.lost:
            label = self._label or "The microphone"
            self.stop()
            self._heard, self._problem = False, {
                "title": f"{label} stopped.", "kind": "audio",
                "fix": "Connect it again, or choose another one."}
            self.changed.emit()

    @Slot()
    def start(self) -> None:
        """Opening a device can take a while, so it never holds up the window."""
        self._turn += 1
        turn, get = self._turn, self._settings.get
        self._on, self._heard, self._problem, self._label = True, False, None, ""
        self._silent = 0
        self.changed.emit()

        def work() -> str:
            with self._line:
                if turn != self._turn:
                    return ""
                return self._recorder.start(
                    sources.create(get("audio.source"), get("audio.device")),
                    lambda level: self.later(self._moved, level), keep=False)

        def started(label: str) -> None:
            if turn == self._turn:
                self._label = label
                self._watch.start()
                self.changed.emit()

        def failed(error: Exception) -> None:
            if turn == self._turn:
                self._on, self._problem = False, problem(error)
                self.changed.emit()

        self.run(work, started, failed)

    @Slot()
    def stop(self) -> None:
        was, self._on = self._on, False
        self._watch.stop()
        self._turn += 1
        self._level, self._problem = 0.0, None
        self.level_changed.emit()
        self.changed.emit()
        if was:
            self.run(lambda: self._let_go(self._turn))

    def _let_go(self, turn: int) -> None:
        with self._line:
            if turn == self._turn:  # otherwise a newer check has already taken over
                self._recorder.stop()

    def close(self) -> None:
        """Dash is leaving, so wait until the device is free."""
        self.stop()
        self._let_go(self._turn)
