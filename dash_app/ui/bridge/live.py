"""The running session, as the interface sees it."""

from __future__ import annotations

import base64
import re
import sqlite3
import time
from typing import Any, List

from PySide6.QtCore import Property, QBuffer, QIODevice, QTimer, Signal, Slot
from PySide6.QtGui import QImage

from dash_app.engine.answers import private
from dash_app.engine.providers import NAMES
from dash_app.engine.session import Session
from dash_app.ui.bridge.base import Bridge, problem
from dash_app.ui.prose import safe

READY = ["Make it shorter", "Explain it simply", "Give an example"]  # follow-ups at a press
_THREAD = 60  # answers of one conversation that stay on the page
_BOXES = 60  # pieces of one answer; the rest shares the last box
_CODE = re.compile(r"```([\w+#.-]*)\n?(.*?)(?:```|\Z)", re.DOTALL)


def _prose(text: str) -> dict:
    """`dense` drops the wide lines of a long table or text: with them, every new word would lay all of it out again."""
    drawn = safe(text)
    return {"code": False, "text": drawn, "language": "", "dense": drawn.count("\n|") > 25 or drawn.count("\n") > 800}


def pieces(text: str) -> List[dict]:
    """Split an answer into prose, which is safe to draw, and code, also while it is still being written."""
    out, end = [], 0
    for match in _CODE.finditer(text):
        if len(out) >= _BOXES:
            return [*out, {"code": True, "text": text[end:].strip(), "language": ""}]
        before = text[end:match.start()].strip()
        if before:
            out.append(_prose(before))
        out.append({"code": True, "text": match.group(2).rstrip(), "language": match.group(1)})
        end = match.end()
    after = text[end:].strip()
    if after:
        out.append(_prose(after))
    return out


def _names(files: List[str]) -> str:
    """The documents that went along, in few words."""
    shown = files if len(files) < 3 else [files[0], f"{len(files) - 1} more files"]
    return " and ".join(shown)


class Live(Bridge):
    state_changed = Signal()
    level_changed = Signal()
    heard_changed = Signal()
    turn_changed = Signal()
    kept_changed = Signal()   # which answers there are, and that one of them is complete
    problem_changed = Signal()
    asked = Signal()
    answered = Signal()
    draft_sent = Signal()

    def __init__(self, session: Session) -> None:
        super().__init__()
        self._session = session
        self._turns: List[dict] = []
        self._index = -1
        self._level, self._source, self._heard, self._waiting = 0.0, "", "", ""
        self._problem: Any = None
        self._silent = False
        self._scope, self._topic = ("all", 0), ""  # what a typed question is answered from
        self._draft = ""  # what is in the box and not asked yet
        self._next = ""   # a question that goes out as soon as this answer ends
        self._pictures: dict = {}  # the last few, so that one can be asked about again
        self._away, self._switched, self._here = False, "", False
        self._draw = QTimer(self, interval=40, singleShot=True)
        self._draw.timeout.connect(self.turn_changed)
        self._heard_draw = QTimer(self, interval=40, singleShot=True)
        self._heard_draw.timeout.connect(self.heard_changed)

    # Called by the session, on any thread.
    def receive(self, name: str, value: Any) -> None:
        self.later(lambda _v: getattr(self, f"_on_{name}")(value))

    def _on_state(self, _state: str) -> None:
        self._silent = False
        if _state == "off":
            self._level, self._heard = 0.0, ""
            self._heard_draw.stop()
            self.level_changed.emit()
            self.heard_changed.emit()
        elif _state == "starting":
            self._away, self._switched, self._here = False, "", False
        elif _state == "listening":
            self._set_problem(None)
        self.state_changed.emit()

    def _on_level(self, level: float) -> None:
        # Rises at once and falls gently, so the bars look like a voice.
        self._level = max(level, self._level * 0.82) if level < self._level else level
        self.level_changed.emit()

    def _on_silent(self, silent: bool) -> None:
        self._silent = silent
        self.state_changed.emit()

    def _on_source(self, label: str) -> None:
        self._source = label
        self.state_changed.emit()

    def _on_away(self, away: bool) -> None:
        self._away = away
        self.state_changed.emit()

    def _on_switched(self, error: Exception) -> None:
        """The service was given up, and this computer goes on."""
        self._switched, self._here = getattr(error, "message", ""), True
        self.state_changed.emit()

    def _on_heard(self, text: str) -> None:
        self._heard, self._waiting = text, ""
        if not text:
            self._heard_draw.stop()
            self.heard_changed.emit()
        elif not self._heard_draw.isActive():
            self.heard_changed.emit()
            self._heard_draw.start(40)

    def _on_ignored(self, _text: str) -> None:
        QTimer.singleShot(1600, lambda: self._on_heard("") if not self._waiting else None)

    def _on_waiting(self, text: str) -> None:
        self._heard, self._waiting = text, text
        self._heard_draw.stop()
        self.heard_changed.emit()

    def _on_problem(self, error: Exception) -> None:
        self._set_problem(problem(error))

    def _set_problem(self, value: Any) -> None:
        self._problem = value
        self.problem_changed.emit()

    def _on_asked(self, turn: dict) -> None:
        turn.update(text="", status="thinking", provider="", seconds=0.0, fell_back="", cut=False,
                    problem=None, notes="", stranger=False, unread=False, kept=False, saw=False, unseen=False, started=time.monotonic())
        # A ready-made follow-up says nothing by itself, so it names its question.
        turn["title"] = f"{turn['question']}: {turn['about']}" if turn["about"] and turn["question"] in READY \
            else turn["question"]
        self._turns = [*self._turns, turn][-_THREAD:]
        self._index = len(self._turns) - 1
        self._heard = self._waiting = ""
        self.heard_changed.emit()
        self.turn_changed.emit()
        self.kept_changed.emit()
        self.asked.emit()

    def _turn(self, number: int) -> dict:
        return next((turn for turn in self._turns if turn["id"] == number), {})

    def _on_partial(self, value: dict) -> None:
        self._turn(value["id"]).update(text=value["text"], status="writing")
        if not self._draw.isActive():
            self._draw.start(40 + len(self._turns[-1].get("text", "")) // 100 if self._turns else 40)  # a long one less often

    def _on_answered(self, value: dict) -> None:
        answer = value["answer"]
        if answer.provider == "ollama":  # it answered, so there is nothing left to check
            self._session.settings.set("ollama.works", True)
        self._turn(value["id"]).update(text=answer.text, status="done", provider=NAMES[answer.provider],
                                       seconds=round(answer.seconds, 1), fell_back=NAMES.get(answer.fell_back, ""),
                                       unsaved=value.get("lost", False), kept=value.get("kept", True),
                                       unread=value.get("unread", False), cut=answer.cut,
                                       own=answer.own, notes=_names(value.get("used", [])),
                                       stranger=value.get("stranger", False),
                                       saw=value.get("saw", False), unseen=value.get("unseen", False))
        self._ended(True)

    def _on_failed(self, value: dict) -> None:
        self._turn(value["id"]).update(status="failed", problem=problem(value["problem"]))
        self._ended(True)

    def _on_cancelled(self, number: int) -> None:
        self._turn(number).update(status="stopped")
        self._ended(False)

    def _busy(self) -> bool:
        return any(turn["status"] in ("thinking", "writing") for turn in self._turns)

    def _ended(self, tell: bool) -> None:
        """An answer is over, so the question that waited for it goes out."""
        failed = bool(self.turn) and self.turn["status"] == "failed"
        waited = self._next if not self._busy() else ""
        if waited:
            self._next = ""
        self.turn_changed.emit()
        self.kept_changed.emit()
        if tell:
            self.answered.emit()
        if waited and not failed:  # after a failure it stays in the box, to be sent when that is mended
            self._draft = ""
            self.draft_sent.emit()
            self.ask(waited)

    @Property(str, notify=state_changed)
    def state(self) -> str:
        return self._session.state

    @Property(bool, notify=state_changed)
    def on(self) -> bool:
        return self._session.state != "off"

    @Property(str, notify=state_changed)
    def source(self) -> str:
        return self._source

    @Property(bool, notify=state_changed)
    def away(self) -> bool:
        """The speech service can't be reached for a moment. What is said meanwhile is kept."""
        return self._away

    @Property(str, notify=state_changed)
    def switched(self) -> str:
        """Why this computer took over from the speech service."""
        return self._switched

    @Property(bool, notify=state_changed)
    def here(self) -> bool:
        """This computer has taken over until listening starts again."""
        return self._here

    @Slot()
    def forget_switch(self) -> None:
        self._switched = ""
        self.state_changed.emit()

    @Property(bool, notify=state_changed)
    def silent(self) -> bool:
        """Dash has listened for a while and nothing at all came in."""
        return self._silent

    @Property(float, notify=level_changed)
    def level(self) -> float:
        return self._level

    @Property(str, notify=heard_changed)
    def heard(self) -> str:
        return self._heard

    @Property(bool, notify=heard_changed)
    def waiting(self) -> bool:
        return bool(self._waiting)

    @Property("QVariant", notify=problem_changed)
    def problem(self) -> Any:
        return self._problem

    @Property("QVariant", notify=turn_changed)
    def turn(self) -> Any:
        return self._turns[self._index] if self._turns else None

    @Property("QVariant", notify=turn_changed)
    def pieces(self) -> List[dict]:
        return pieces(self._turns[self._index]["text"]) if self._turns else []

    @Property("QVariant", constant=True)
    def ready_made(self) -> List[str]:
        return READY

    def _first(self) -> int:
        """Where the answers begin that the answer window can go back to."""
        return max(0, len(self._turns) - self._session.settings.get("overlay.cards"))

    @Property(int, notify=turn_changed)
    def index(self) -> int:
        return self._index - self._first()

    @Property(int, notify=turn_changed)
    def count(self) -> int:
        return len(self._turns) - self._first()

    @Property("QVariant", notify=kept_changed)
    def kept(self) -> List[int]:
        """The numbers of the answers that the answer window can go back to, oldest first."""
        return [turn["id"] for turn in self._turns[self._first():]]

    @Property("QVariant", notify=kept_changed)
    def thread(self) -> List[int]:
        """The numbers of the whole conversation, oldest first."""
        return [turn["id"] for turn in self._turns]

    @Slot(int, result="QVariant")
    def read(self, number: int) -> dict:
        turn = self._turn(number)
        return {**turn, "title": turn.get("title", ""), "pieces": pieces(turn.get("text", ""))}

    @Property(float, notify=kept_changed)
    def chat(self) -> float:
        """The conversation that the next answer belongs to, 0 for a new one."""
        return self._session.chat

    @Property("QVariant", notify=kept_changed)
    def scope(self) -> dict:
        return {"kind": self._scope[0], "id": self._scope[1], "title": self._topic}

    @Slot(str)
    @Slot(str, int, str)
    def about(self, kind: str, ident: int = 0, title: str = "") -> None:
        """Answer typed questions from everything, the documents, all meetings, or one of them."""
        self._scope, self._topic = (kind, ident), title
        self.kept_changed.emit()

    @Slot(int, str, str)
    def ask_meeting(self, ident: int, title: str, text: str) -> None:
        """A question on the page of a meeting begins a conversation about it."""
        self.clear()
        self.about("meeting", ident, title)
        self.ask(text)

    @Slot()
    def pick_up(self) -> None:
        """Show what was talked about just before Dash was closed, which it still remembers."""
        if not self._turns and self._session.untouched:
            try:
                last = next((newest for chat, newest, _title, _used in self._session.history.chats() if chat == self._session.chat), 0)
            except sqlite3.Error:
                return
            if last:
                self.carry_on(last)

    @Slot(int, result=bool)
    def carry_on(self, ident: int) -> bool:
        """Open the conversation of an old answer again."""
        try:
            entries = self._session.carry_on(ident)
        except (sqlite3.Error, OSError):
            return False
        if not entries:
            return False
        self._pictures, self._next, self._scope, self._topic = {}, "", ("all", 0), ""
        self._turns = [dict(id=-1000 - one.id, question=one.question, title=one.question, source=one.source, about="", text=one.answer,
                            status="done", provider=NAMES.get(one.provider, one.provider), seconds=round(one.seconds, 1), own=one.own,
                            kept=True, notes="", fell_back="", cut=False, problem=None, stranger=False, unread=False, saw=False,
                            unseen=False, unsaved=False) for one in entries][-_THREAD:]
        self._index = len(self._turns) - 1
        self.turn_changed.emit()
        self.kept_changed.emit()
        return True

    @Slot(str, result="QVariant")
    def split(self, text: str) -> List[dict]:
        return pieces(text)

    @Slot()
    def toggle(self) -> None:
        if self._session.state == "off":
            self._set_problem(None)
            self._session.start()
        else:
            # Stopping waits for the listener, so it must not hold up the interface.
            self.run(self._session.stop)

    @Slot()
    def stop(self) -> None:
        self.run(self._session.stop)

    def restart(self) -> None:
        """Listen again with changed settings."""
        self.run(self._session.stop, lambda _v: self._session.start())

    @Property(str, constant=True)
    def draft(self) -> str:
        """Read once by the page, each time it opens."""
        return self._draft

    @Slot(str)
    def write(self, text: str) -> None:
        self._draft = text
        if self._next and text.strip() != self._next:  # changed since, so it waits for Enter again
            self._next = ""
            self.turn_changed.emit()

    @Property(str, notify=turn_changed)
    def queued(self) -> str:
        """What goes out when the answer that is being written ends."""
        return self._next

    @Slot(str)
    def ask_next(self, text: str) -> None:
        """A question typed while an answer is written. Empty takes it back."""
        self._next = text.strip() if self._busy() else ""
        self.turn_changed.emit()

    @Slot(str)
    def ask(self, text: str) -> None:
        """A typed question. It follows up on the answer that is showing, unless nothing is remembered."""
        settings, turn = self._session.settings, self.turn
        # What stayed at home is not carried to a company, so there the question stands by itself.
        self._follow(text, settings.get("memory.turns") > 0
                     and not (turn and turn.get("own") and not private(settings)))

    @Slot(str)
    def refine(self, text: str) -> None:
        """One of the ready-made follow-ups, which make no sense without the answer."""
        turn = self.turn or {}
        # In the history it needs the question it belongs to, unless that one was not to be kept.
        self._follow(text, True, f"{text}: {turn.get('about') or turn.get('question')}" if turn.get("kept") else "")

    def _follow(self, text: str, along: bool, title: str = "") -> None:
        turn = self.turn
        after = (turn["question"], turn["text"]) if along and turn and turn["status"] == "done" \
            and turn["source"] != "screen" else None
        if text.strip():
            self._session.ask(text.strip(), source="typed", after=after,
                              about=(turn.get("about") or turn["question"]) if after else "",
                              stayed=bool(after and turn.get("own")), title=title, scope=self._scope)

    @Slot()
    def ask_waiting(self) -> None:
        if self._waiting:
            self._session.ask(self._waiting)

    @Slot(str)
    def ask_selection(self, text: str) -> None:
        self._session.ask_selection(text)

    @staticmethod
    def _pack(image: QImage) -> tuple:
        """Shrink to what the models read well."""
        if max(image.width(), image.height()) > 1600:
            from PySide6.QtCore import Qt
            image = image.scaled(1600, 1600, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        image.save(buffer, "PNG")
        return "image/png", base64.b64encode(bytes(buffer.data())).decode()

    def ask_image(self, image: QImage) -> None:
        self._look(self._pack(image))

    def pack(self, image: Any) -> Any:
        """The same for a question that was heard. Runs on the thread of its answer."""
        return self._pack(image) if image is not None else None

    def _look(self, picture: tuple) -> None:
        number = self._session.ask_image(*picture)
        self._pictures = dict([*self._pictures.items(), (number, picture)][-3:])

    @Slot()
    def again(self) -> None:
        """Ask the current question once more."""
        turn = self.turn
        if turn and turn["source"] in ("voice", "typed"):
            self._session.ask(turn["question"], source=turn["source"], scope=self._scope)
        elif turn and turn["source"] == "text":
            self._session.ask_selection(turn["question"])
        elif turn and turn["id"] in self._pictures:
            self._look(self._pictures[turn["id"]])

    def forget(self, answer: str) -> None:
        """An answer that was deleted leaves the answer window too."""
        gone = next((turn for turn in reversed(self._turns) if answer and turn["text"] == answer), None)
        self._turns = [turn for turn in self._turns if turn is not gone]
        self._index = min(self._index, len(self._turns) - 1)
        self.turn_changed.emit()
        self.kept_changed.emit()

    @Slot()
    def cancel(self) -> None:
        """Stop the answer that is showing."""
        if self.turn:
            self._session.cancel_answer(self.turn["id"])

    @Slot(int)
    def move(self, step: int) -> None:
        wanted = min(max(self._index + step, self._first()), len(self._turns) - 1)
        if wanted != self._index:
            self._index = wanted
            self.turn_changed.emit()

    @Slot()
    def clear(self) -> None:
        """Start a new topic with an empty answer window. Saved history stays."""
        self._session.start_fresh()
        self._turns, self._index, self._pictures, self._next = [], -1, {}, ""
        self._scope, self._topic = ("all", 0), ""
        self.turn_changed.emit()
        self.kept_changed.emit()

    @Property(bool, notify=kept_changed)
    def secret(self) -> bool:
        """This conversation is not saved. It is gone with the next one, or when Dash closes."""
        return self._session.secret

    @Slot(bool)
    def hide(self, on: bool) -> None:
        self.clear()
        self._session.secret = on
        self.kept_changed.emit()

    @Slot()
    def dismiss(self) -> None:
        self._set_problem(None)
