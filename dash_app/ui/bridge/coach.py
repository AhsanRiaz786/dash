"""Practice questions, and the sound check, as the interface sees them."""

from __future__ import annotations

from typing import Any, Dict, List

from PySide6.QtCore import Property, Signal, Slot

from dash_app.engine import practice, prompts, sources
from dash_app.engine.errors import AnswerError
from dash_app.engine.recorder import Recorder
from dash_app.engine.session import Session
from dash_app.ui.bridge.base import Bridge, problem


def _smooth(before: float, now: float) -> float:
    return now if now > before else max(now, before * 0.82)


class Coach(Bridge):
    """Phases: ready, recording, writing, thinking, feedback."""

    changed = Signal()
    level_changed = Signal()

    def __init__(self, session: Session) -> None:
        super().__init__()
        self._session = session
        self._deck = practice.Deck()
        self._recorder = Recorder()
        self._topic, self._phase = "", "ready"
        self._question = self._deck.next("")
        self._answer, self._feedback = "", {}
        self._problem: Any = None
        self._level = 0.0
        self._round = 0
        self._done = 0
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

    @Slot(str)
    def pick(self, topic: str) -> None:
        self._topic = topic
        self.next()

    @Slot()
    def next(self) -> None:
        self._round += 1
        if self._recorder.on:
            self.run(self._recorder.stop)
        self._question = self._deck.next(self._topic)
        self._answer, self._feedback = "", {}
        self._set("ready")

    @Slot()
    def again(self) -> None:
        self._round += 1
        self._answer, self._feedback = "", {}
        self._set("ready")

    def _heard(self, level: float) -> None:
        self._level = _smooth(self._level, level)
        self.level_changed.emit()

    @Slot()
    def record(self) -> None:
        """Start recording, or stop and turn what was said into text."""
        if self._recorder.on:
            self._write_down()
            return
        try:
            self._recorder.start(self.make_microphone(),
                                 lambda level: self.later(self._heard, level))
        except sources.AudioError as error:
            self._set("ready", problem(error))
            return
        self._set("recording")

    def _write_down(self) -> None:
        current = self._round
        self._set("writing")

        def work() -> str:
            audio = self._recorder.stop()
            self._session.warm_up()
            text = self._session.transcriber.text(audio, 20) if len(audio) else ""
            if not text:
                raise AnswerError("quiet", "Dash didn't catch that.",
                                  "Speak a little closer to the microphone, or type your answer.")
            return text

        def wrote(text: str) -> None:
            if current == self._round:
                self._answer = f"{self._answer} {text}".strip()
                self._set("ready")

        self.run(work, wrote, lambda error: self._set("ready", problem(error)))

    @Slot(str)
    def submit(self, answer: str) -> None:
        self._answer = answer.strip()
        if not self._answer:
            return
        current, question = self._round, self._question
        self._set("thinking")

        def show(text: str) -> None:
            if current == self._round:
                self._feedback = practice.feedback(text)
                self.changed.emit()

        def ended(answer: Any) -> None:
            if current != self._round:
                return
            show(answer.text)
            self._done += 1
            if self._session.settings.get("history.save"):
                self._session.history.add(
                    "practice", question.text,
                    f"**You said**\n\n{self._answer}\n\n**Feedback**\n\n{answer.text}",
                    answer.provider, answer.seconds)
            self._set("feedback")

        self.run(lambda: self._session.answerer.ask(
            prompts.practice(question.text, self._answer), "practice",
            lambda text: self.later(show, text)), ended,
            lambda error: self._set("ready", problem(error)) if current == self._round else None)


class SoundCheck(Bridge):
    """A level meter for choosing where to listen, without transcribing anything."""

    changed = Signal()
    level_changed = Signal()

    def __init__(self, settings) -> None:
        super().__init__()
        self._settings = settings
        self._recorder = Recorder()
        self._label, self._level, self._heard, self._problem = "", 0.0, False, None

    @Property(bool, notify=changed)
    def on(self) -> bool:
        return self._recorder.on

    @Property(str, notify=changed)
    def label(self) -> str:
        return self._label

    @Property(bool, notify=changed)
    def heard(self) -> bool:
        """Something louder than background noise arrived."""
        return self._heard

    @Property(float, notify=level_changed)
    def level(self) -> float:
        return self._level

    @Property("QVariant", notify=changed)
    def problem(self) -> Any:
        return self._problem

    def _moved(self, level: float) -> None:
        self._level = _smooth(self._level, level)
        self.level_changed.emit()
        if level > 0.35 and not self._heard:
            self._heard = True
            self.changed.emit()

    @Slot()
    def start(self) -> None:
        self._heard, self._problem = False, None
        try:
            source = sources.create(self._settings.get("audio.source"),
                                    self._settings.get("audio.device"))
            self._label = self._recorder.start(
                source, lambda level: self.later(self._moved, level), keep=False)
        except sources.AudioError as error:
            self._problem = problem(error)
        self.changed.emit()

    @Slot()
    def stop(self) -> None:
        self._recorder.stop()
        self._level = 0.0
        self.level_changed.emit()
        self.changed.emit()
