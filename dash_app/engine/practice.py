"""Practice questions and feedback on spoken or typed answers."""

from __future__ import annotations

import contextlib
import json
import random
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from dash_app.core import log, paths, store

_log = log.get("practice")
OWN = "Yours"
MOST = 200  # of the person's own questions
_MARKS = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s*")
_LINE = re.compile(r"^\**(WORKED|IMPROVE|TRY)\**\s*:\**\s*(.+)$", re.IGNORECASE)


@dataclass(frozen=True)
class Question:
    topic: str
    text: str
    listen_for: str  # what a strong answer covers


def bank() -> Dict[str, List[Question]]:
    raw = json.loads(paths.asset("practice.json").read_text(encoding="utf-8"))
    return {topic: [Question(topic, item["ask"], item["cover"]) for item in items]
            for topic, items in raw.items()}


def read_questions(text: str) -> List[Question]:
    """One question per line, with or without a number and " | what to cover"."""
    found = []
    for line in text.splitlines():
        asked, _, cover = _MARKS.sub("", line.strip().strip("*")).partition("|")
        if len(asked.strip()) >= 8:
            found.append(Question(OWN, asked.strip()[:400], cover.strip()[:200]))
    return found


def _together(first: List[Question], more: List[Question]) -> List[Question]:
    """Both lists without repeats, as many as Dash keeps."""
    known = {q.text.casefold(): q for q in first}
    for question in more:
        known.setdefault(question.text.casefold(), question)
    return list(known.values())[:MOST]


class Own:
    """The person's own questions, kept in a small file next to the settings."""

    def __init__(self) -> None:
        self.questions: List[Question] = []
        self.unsaved = False  # True while the file does not have the newest questions
        self.unread = False   # True while another program keeps Dash from reading the file
        self._read()

    def _read(self) -> None:
        file = paths.own_questions_file()
        try:
            saved = json.loads(file.read_text(encoding="utf-8"))
            found = [Question(OWN, str(q["ask"]), str(q["cover"])) for q in saved]
        except FileNotFoundError:
            found = []
        except OSError as error:
            _log.warning("The own questions could not be read: %s", error)
            self.unread = True
            return
        except (ValueError, KeyError, TypeError):
            store.set_aside(file, "own questions")
            found = []
        self.unread = False
        self.questions = _together(found, self.questions)

    def mend(self) -> bool:
        """Try again what failed: read the file, then save what is new. True when all is well."""
        if self.unread:
            self._read()
        if self.unsaved and not self.unread:
            self._keep(self.questions)
        return not self.unread and not self.unsaved

    def add(self, more: List[Question]) -> int:
        """Returns how many were new and fitted in."""
        self.mend()
        before = len(self.questions)
        self._keep(_together(self.questions, more))
        return len(self.questions) - before

    def remove(self, index: int) -> None:
        self._keep([q for at, q in enumerate(self.questions) if at != index])

    def clear(self) -> bool:
        """False when the file is still there."""
        self.questions, self.unsaved, self.unread = [], False, False
        file = paths.own_questions_file()
        try:
            file.with_suffix(".part").unlink(missing_ok=True)
            file.unlink(missing_ok=True)
        except OSError as error:
            _log.warning("The own questions could not be deleted: %s", error)
            return False
        return True

    def _keep(self, questions: List[Question]) -> None:
        self.questions = questions
        if self.unread:  # the file has questions that Dash does not know yet
            self.unsaved = True
            return
        file = paths.own_questions_file()
        part = file.with_suffix(".part")
        try:
            part.write_text(json.dumps([{"ask": q.text, "cover": q.listen_for} for q in questions],
                                       ensure_ascii=False, indent=1), encoding="utf-8")
            part.replace(file)
            self.unsaved = False
        except OSError as error:
            _log.warning("The own questions could not be saved: %s", error)
            self.unsaved = True
            with contextlib.suppress(OSError):
                part.unlink(missing_ok=True)


class Deck:
    """Deals questions without repeating one until the topic runs out."""

    def __init__(self, own: Optional[Own] = None) -> None:
        self._bank, self.own = bank(), own
        self._left: Dict[str, List[Question]] = {}

    def shuffle(self) -> None:
        self._left.clear()

    @property
    def topics(self) -> List[str]:
        return list(self._bank)

    def next(self, topic: str = "") -> Question:
        pool = self._left.get(topic)
        if not pool:
            mine = list(self.own.questions) if self.own else []
            if topic == OWN and mine:
                pool = mine
            elif topic in self._bank:
                pool = list(self._bank[topic])
            else:
                pool = [q for questions in self._bank.values() for q in questions] + mine
            random.shuffle(pool)
            self._left[topic] = pool
        return pool.pop()

    def find(self, text: str) -> Question:
        """The question with these words, also when it is no longer in the deck."""
        mine = list(self.own.questions) if self.own else []
        known = [q for questions in self._bank.values() for q in questions] + mine
        return next((q for q in known if q.text == text), Question(OWN, text, ""))

    def deal(self, topic: str, count: int) -> List[Question]:
        """Different questions for one interview, from other topics when this one is too small."""
        mine = list(self.own.questions) if self.own else []
        first = mine if topic == OWN else list(self._bank.get(topic, []))
        rest = [q for questions in self._bank.values() for q in questions if q not in first]
        rest += [] if topic else mine
        random.shuffle(first)
        random.shuffle(rest)
        return [*first, *rest][:count]


def record(said: str, coach: str = "") -> str:
    """How one practice answer is kept in the history."""
    return f"**You said**\n\n{said}" + (f"\n\n**Feedback**\n\n{coach}" if coach else "")


def recall(text: str) -> Dict[str, str]:
    """What `record` kept, in its parts again."""
    said, _, coach = text.partition("\n\n**Feedback**\n\n")
    return {"said": said.removeprefix("**You said**").strip(), **(feedback(coach) if coach else feedback(""))}


def readable(text: str) -> str:
    """What `record` kept, as a person would write it: to copy, or for the table."""
    parts = recall(text)
    names = (("said", "You said"), ("worked", "What worked"), ("improve", "What to change"), ("try", "Try saying"))
    return "\n\n".join(f"{name}: {parts[key]}" for key, name in names if parts[key])


def feedback(text: str) -> Dict[str, str]:
    """Split the coach's reply into its three parts, however it was dressed up."""
    parts = {"worked": "", "improve": "", "try": ""}
    for line in text.splitlines():
        match = _LINE.match(line.strip())
        if match:
            parts[match.group(1).lower()] = match.group(2).strip().strip("*").strip()
    if not any(parts.values()):
        parts["improve"] = text.strip()
    return parts
