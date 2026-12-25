"""Practice questions and feedback on spoken or typed answers."""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from dash_app.core import paths

OWN = "Yours"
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


class Own:
    """The person's own questions, kept in a small file next to the settings."""

    def __init__(self) -> None:
        self.questions: List[Question] = []
        try:
            saved = json.loads(paths.own_questions_file().read_text(encoding="utf-8"))
            self.questions = [Question(OWN, str(q["ask"]), str(q["cover"])) for q in saved]
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def add(self, more: List[Question]) -> int:
        known = {q.text.casefold() for q in self.questions}
        fresh = [q for q in more if q.text.casefold() not in known]
        self._keep([*self.questions, *fresh][:200])
        return len(fresh)

    def remove(self, index: int) -> None:
        self._keep([q for at, q in enumerate(self.questions) if at != index])

    def _keep(self, questions: List[Question]) -> None:
        self.questions = questions
        file = paths.own_questions_file()
        part = file.with_suffix(".part")
        part.write_text(json.dumps([{"ask": q.text, "cover": q.listen_for} for q in questions],
                                   ensure_ascii=False, indent=1), encoding="utf-8")
        part.replace(file)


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
