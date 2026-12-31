"""What the person probably wants to do next.

It looks at what is on this computer: open tasks, the last meeting, what they prepare for, and at
which hours they usually do something. Only the kind of an action and its time are remembered, never
a word of what was said or typed, and nothing of it leaves the computer.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

HOUR, DAY = 3600.0, 86_400.0
# What somebody who uses Dash for this wants more often.
LEANS = {"interviews": {"practice": 10, "documents": 6}, "speaking": {"practice": 12}, "meetings": {"notes": 14}, "calls": {"notes": 8},
         "classes": {"notes": 10, "documents": 4}, "questions": {"region": 10, "text": 8}}
MOST = 80               # actions that are remembered
REST = 7 * DAY          # how long a suggestion stays away after it was sent away
KINDS = ("notes", "practice", "region", "text", "documents", "meetings")


@dataclass(frozen=True)
class Idea:
    id: str             # the same thing keeps the same one, so it can be sent away
    kind: str
    title: str
    note: str = ""
    icon: str = ""
    where: str = ""     # the page it opens, or the number of what it is about


@dataclass
class Facts:
    now: float
    can_listen: bool = True
    files: str = ""                 # the size of the speech files that are still missing
    cloud_speech: bool = False
    taken: bool = False             # another app has the keys that start listening
    tasks: List[Tuple[int, int, str, float]] = field(default_factory=list)   # meeting, place, text, when it began
    meeting: Optional[Tuple[int, str, float]] = None                         # number, title, when it ended
    chat: Optional[Tuple[int, str, float]] = None                            # number, first question, last used
    goal: str = ""
    about: str = ""
    name: str = ""
    uses: Tuple[str, ...] = ()
    documents: int = 0
    keys: Dict[str, str] = field(default_factory=dict)


def short(text: str, most: int = 52) -> str:
    """The first line, cut between two words."""
    line = " ".join((text.strip().splitlines() or [""])[0].split())
    if len(line) <= most:
        return line
    return line[:most].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"


class Habits:
    """When the person did what. Kept as one line of text between two runs."""

    def __init__(self, text: str = "") -> None:
        self._seen: List[Tuple[str, float]] = []
        try:
            for kind, at in json.loads(text or "[]"):
                if kind in KINDS and isinstance(at, (int, float)):
                    self._seen.append((kind, float(at)))
        except (ValueError, TypeError):
            pass                    # a damaged line only means that it learns again

    def text(self) -> str:
        return json.dumps([[kind, round(at)] for kind, at in self._seen])

    def add(self, kind: str, now: float) -> bool:
        """False when it is no news: the same thing again within ten minutes."""
        if kind not in KINDS or any(one == kind and 0 <= now - at < 600 for one, at in self._seen):
            return False
        self._seen = [*self._seen, (kind, now)][-MOST:]
        return True

    @staticmethod
    def _apart(at: float, now: float) -> float:
        """Hours between the two times of day."""
        def hours(moment: float) -> float:
            local = time.localtime(moment)
            return local.tm_hour + local.tm_min / 60
        far = abs(hours(at) - hours(now))
        return min(far, 24 - far)

    def pull(self, kind: str, now: float) -> float:
        """How much this moment calls for it, from 0 to about 30."""
        sum_ = 0.0
        for one, at in self._seen:
            if one != kind or at > now:
                continue
            same_day = time.localtime(at).tm_wday == time.localtime(now).tm_wday
            sum_ += 0.5 ** ((now - at) / (10 * DAY)) * (0.4 + 2 * math.exp(-(self._apart(at, now) / 1.2) ** 2)) * (1.4 if same_day else 1)
        return 30 * (1 - math.exp(-sum_ / 6))

    def usual(self, kind: str, now: float) -> bool:
        """They did it around this hour on three different days of the last two weeks."""
        days = {time.localtime(at)[:3] for one, at in self._seen
                if one == kind and HOUR < now - at < 14 * DAY and self._apart(at, now) <= 1}
        return len(days) >= 3


def greeting(name: str, now: float) -> str:
    hour = time.localtime(now).tm_hour
    words = "Good morning" if 5 <= hour < 12 else "Good afternoon" if 12 <= hour < 18 else "Good evening"
    first = short(name.split(",")[0], 24)
    return f"{words}, {first}" if first else words


def ideas(facts: Facts, habits: Habits, away: Dict[str, float], most: int = 3) -> List[Idea]:
    now = facts.now
    found: List[Tuple[float, Idea]] = []

    def add(weight: float, idea: Idea) -> None:
        if away.get(idea.id, 0) <= now:
            usual = idea.kind in KINDS and habits.usual(idea.kind, now)
            if usual and not idea.note:
                idea = Idea(idea.id, idea.kind, idea.title, "Usual for now", idea.icon, idea.where)
            weight += sum(LEANS.get(use, {}).get(idea.kind, 0) for use in facts.uses)
            found.append((weight + (habits.pull(idea.kind, now) if idea.kind in KINDS else 0), idea))

    if not facts.can_listen:
        if facts.cloud_speech:
            add(100, Idea("speech", "open", "Set up speech", icon="key-round", where="settings.listening"))
        elif facts.files:
            add(100, Idea("files", "files", "Get the speech files", facts.files, "download"))
    elif facts.taken:
        add(45, Idea("keys", "open", "Choose other keys to start listening", "Taken by another app", "keyboard", "settings.shortcuts"))

    fresh = [task for task in facts.tasks if now - task[3] < 21 * DAY]
    if fresh:
        meeting, place, text, _began = max(fresh, key=lambda task: task[3])
        add(34, Idea(f"task.{meeting}.{place}", "open", short(text), f"1 of {len(fresh)} to do" if len(fresh) > 1 else "To do", "list-checks", f"meetings.{meeting}"))
    if facts.meeting:
        number, title, ended = facts.meeting
        age = now - ended
        if age < 3 * DAY and not (fresh and max(fresh, key=lambda task: task[3])[0] == number):
            add(30 if age < 6 * HOUR else 15, Idea(f"meeting.{number}", "meetings", f"Look back at {short(title, 38)}", icon="notebook-text", where=f"meetings.{number}"))
    if facts.chat:
        number, question, used = facts.chat
        if now - used < DAY:
            add(24 if now - used < 3 * HOUR else 13, Idea(f"chat.{number}", "chat", f"Carry on: {short(question, 42)}", icon="message-circle", where=str(number)))

    if facts.goal:
        add(22, Idea("practice", "practice", f"Practise: {short(facts.goal, 50)}", icon="messages-square", where="practice"))
    else:
        add(9, Idea("practice", "practice", "Practise an interview", icon="messages-square", where="practice"))
    if not facts.about and not facts.goal:
        add(16, Idea("about", "open", "Tell Dash about your work", icon="user-round", where="profile"))
    if not facts.documents:
        add(20 if facts.goal else 12, Idea("documents", "documents", "Add your résumé or notes", icon="file-text", where="documents"))
    if facts.can_listen:
        add(14, Idea("notes", "notes", "Take notes in a meeting", icon="audio-lines"))
    add(8, Idea("region", "region", "Ask about part of the screen", facts.keys.get("region", ""), "crop"))
    add(7, Idea("text", "text", "Ask about selected text", facts.keys.get("text", ""), "mouse-pointer-2"))
    found.sort(key=lambda one: -one[0])
    return [idea for _weight, idea in found[:most]]
