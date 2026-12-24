"""Practice questions and feedback on spoken or typed answers."""

from __future__ import annotations

import json
import random
import re
from dataclasses import dataclass
from typing import Dict, List

from dash_app.core import paths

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


class Deck:
    """Deals questions without repeating one until the topic runs out."""

    def __init__(self) -> None:
        self._bank = bank()
        self._left: Dict[str, List[Question]] = {}

    @property
    def topics(self) -> List[str]:
        return list(self._bank)

    def next(self, topic: str = "") -> Question:
        pool = self._left.get(topic)
        if not pool:
            pool = list(self._bank[topic]) if topic else [q for qs in self._bank.values() for q in qs]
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
