"""Notes of a meeting: what was heard, and what a model makes of it.

Every task, decision and open question carries the number of the line it came from. Dash checks
on this computer that the line says so, and marks what it cannot find there.
"""

from __future__ import annotations

import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Set

from dash_app.core.store import fold

ME = "me"
ENOUGH = 25          # words; less than this is no meeting
_JOIN, _LONG = 5.0, 320      # seconds between lines that belong together, and characters of one line
_NEAR = 15.0         # seconds in which the microphone can pick up the speakers
_KINDS = {"TASK": "tasks", "DECISION": "decisions", "OPEN": "open"}
_ENTRY = re.compile(r"^[\s*\-•]*(TITLE|GIST|TASK|DECISION|OPEN)\**\s*[:|]\s*\**\s*(.+?)\s*$", re.IGNORECASE)
_COMMON = set("about after again also been before being could does doing done from have here into just like make "
              "need needs next only other over please should some than that their them then there these they thing "
              "this those until very want were what when where which will with would your".split())


@dataclass(frozen=True)
class Line:
    at: float    # seconds since the meeting began
    who: str     # ME for the person's own microphone, otherwise empty
    text: str


class Talk:
    """What is said, as it is heard. It lives in memory until it is kept."""

    def __init__(self) -> None:
        self.began, self._start = time.time(), time.monotonic()
        self._lock, self._lines = threading.Lock(), []  # type: ignore[var-annotated]
        self.alone = False   # the own voice could not be heard

    def hear(self, text: str, long: float = 0.0, who: str = "") -> None:
        """`long` is how many seconds it took to say."""
        with self._lock:
            self._lines.append(Line(max(0.0, time.monotonic() - self._start - long), who, text))

    @property
    def lasted(self) -> float:
        return time.monotonic() - self._start

    def lines(self) -> List[Line]:
        with self._lock:
            return tidy(self._lines)


def words(text: str) -> Set[str]:
    """What a sentence is about. The first letters are enough, so that "sends" finds "send"."""
    return {word if word.isdigit() else word[:5] for word in re.findall(r"[^\W_]+", fold(text))
            if word.isdigit() or len(word) > 3 and word not in _COMMON}


def tidy(lines: Sequence[Line]) -> List[Line]:
    """In order, without the echo of the speakers in the microphone, and with short lines put together."""
    lines = sorted(lines, key=lambda line: line.at)
    call = [(line.at, set(re.findall(r"\w+", line.text.casefold()))) for line in lines if line.who != ME]
    out: List[Line] = []
    for line in lines:
        if line.who == ME:
            said = set(re.findall(r"\w+", line.text.casefold()))
            near = set().union(*(theirs for at, theirs in call if abs(at - line.at) < _NEAR))
            if len(said & near) >= 0.8 * len(said):
                continue
        last = out[-1] if out else None
        # Half a sentence goes with its other half.
        if last and last.who == line.who and not last.text.endswith((".", "?", "!")) and line.at - last.at < _JOIN + len(last.text) / 14 \
                and len(last.text) + len(line.text) < _LONG:
            out[-1] = Line(last.at, last.who, f"{last.text} {line.text}")
        else:
            out.append(line)
    return out


def clock(seconds: float) -> str:
    minutes, rest = divmod(int(seconds), 60)
    return f"{minutes // 60}:{minutes % 60:02}:{rest:02}" if minutes >= 60 else f"{minutes}:{rest:02}"


def parts(lines: Sequence[Line], room: int) -> List[str]:
    """The numbered lines, in pieces that a model can read at once."""
    out, now = [], ""
    for number, line in enumerate(lines):
        row = f"{number} [{clock(line.at)}] {'Me: ' if line.who == ME else ''}{line.text}\n"
        if now and len(now) + len(row) > room:
            out.append(now)
            now = ""
        now += row
    return out + ([now] if now else [])


def _support(claim: Set[str], lines: Sequence[Line], number: int, beside: int = 2) -> float:
    """How much of the claim stands in this line or right beside it."""
    around = words(" ".join(line.text for line in lines[max(0, number - beside):number + beside + 1]))
    return len(claim & around) / len(claim) if claim else 0.0


def sentence(claim: Set[str], line: Line) -> Dict[str, Any]:
    """The part of a line that says it, with the moment it was said."""
    said = re.split(r"(?<=[.?!])\s+", line.text)
    best = max(range(len(said)), key=lambda n: len(claim & words(said[n])))
    before = sum(len(one) + 1 for one in said[:best])
    return {"at": line.at + before / 14, "me": line.who == ME, "text": said[best]}


def check(item: Dict[str, Any], lines: Sequence[Line]) -> Dict[str, Any]:
    """Tie an entry to the line that says it, or mark it as not found."""
    claim = words(item["text"])
    number = item["line"] if 0 <= item["line"] < len(lines) else -1
    if (_support(claim, lines, number) if number >= 0 else 0) < 0.4:
        best = max(range(len(lines)), key=lambda n: (_support(claim, lines, n), _support(claim, lines, n, 0)), default=-1)
        number = best if best >= 0 and _support(claim, lines, best) >= 0.5 else -1
    due = item.get("due", "")
    if due and (number < 0 or not words(due) & words(" ".join(
            line.text for line in lines[max(0, number - 3):number + 4]))):
        due = ""  # a day that nobody said
    said = sentence(claim, lines[number]) if number >= 0 else None
    return {**item, "line": number, "sure": number >= 0, "said": said, **({"due": due} if "due" in item else {})}


def read(text: str, lines: Sequence[Line], names: Sequence[str] = ()) -> Dict[str, Any]:
    """What the model wrote, checked against what was said."""
    out: Dict[str, Any] = {"title": "", "gist": "", "tasks": [], "decisions": [], "open": []}
    mine = {"me", "you", "user", *(fold(name) for name in names if name)}
    for row in text.splitlines():
        found = _ENTRY.match(row)
        if not found:
            continue
        kind, rest = found[1].upper(), found[2].strip().strip("*")
        if kind in ("TITLE", "GIST"):
            out[kind.lower()] = out[kind.lower()] or rest
            continue
        cells = [cell.strip().strip("*") for cell in rest.split("|")]
        number = re.search(r"\d+", cells.pop()) if len(cells) > 1 else None
        item: Dict[str, Any] = {"line": int(number[0]) if number else -1}
        if kind == "TASK":
            who, due = (cells + ["", ""])[:2] if len(cells) >= 3 else ("", "")
            who, due = ("" if fold(cell) in ("", "-", "none", "nobody", "unclear", "unknown", "not said", "n/a") else cell
                        for cell in (who, due))
            item.update(text=cells[-1], who="" if fold(who) in mine else who, mine=fold(who) in mine, due=due, done=False)
        else:
            item["text"] = " ".join(cells)
        item["text"] = item["text"][:400]
        if len(item["text"]) > 3:
            out[_KINDS[kind]].append(check(item, lines))
    return out


def join(pieces: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """One set of notes from several pieces, each entry once."""
    out = {"title": pieces[0]["title"], "gist": " ".join(filter(None, (one["gist"] for one in pieces)))}
    for kind in _KINDS.values():
        kept: List[Dict[str, Any]] = []
        for item in (item for one in pieces for item in one[kind]):
            claim = words(item["text"])
            if not any(claim and len(claim & words(other["text"])) >= 0.75 * len(claim | words(other["text"]))
                       and other.get("who") == item.get("who") for other in kept):
                kept.append(item)
        out[kind] = kept
    return out


def heard_enough(lines: Sequence[Line]) -> bool:
    return sum(len(line.text.split()) for line in lines) >= ENOUGH


def transcript(notes: Dict[str, Any]) -> str:
    """Everything that was said, one line each. Empty when it was not kept."""
    return "\n".join(f"{clock(line['at'])}  {'You: ' if line['who'] == ME else ''}{line['text']}" for line in notes.get("lines", []))


def excerpt(notes: Dict[str, Any], question: str, room: int) -> str:
    """The transcript, or the parts of it that fit the question when all of it is too long."""
    lines = transcript(notes).splitlines()
    if sum(len(line) + 1 for line in lines) <= room:
        return "\n".join(lines)
    asked = words(question)
    ranked = sorted(range(len(lines)), key=lambda n: (-len(asked & words(lines[n])), n))
    kept: set = set()
    for n in ranked:
        near = {m for m in range(max(0, n - 1), min(len(lines), n + 3))} - kept      # what was said around it
        room -= sum(len(lines[m]) + 1 for m in near)
        if room < 0:
            break
        kept |= near
    return "\n".join(line for n, line in enumerate(lines) if n in kept)


def as_text(title: str, notes: Dict[str, Any], whole: bool = False) -> str:
    """To paste into a mail or a chat, or to save with everything that was said."""
    def row(item: Dict[str, Any], who: str = "") -> str:
        return f"- {who + ': ' if who else ''}{item['text']}" + (f" ({item['due']})" if item.get("due") else "") \
            + ("" if item["sure"] else " [check this]")

    blocks = [f"{title}\n\n{notes['gist']}".strip()]
    tasks = [row(item, "Me" if item["mine"] else item["who"] or "Nobody named") for item in
             sorted(notes["tasks"], key=lambda item: not item["mine"])]
    for name, rows in (("Tasks", tasks), ("Decisions", [row(item) for item in notes["decisions"]]),
                       ("Still open", [row(item) for item in notes["open"]])):
        if rows:
            blocks.append(name + "\n" + "\n".join(rows))
    said = transcript(notes) if whole else ""
    return "\n\n".join(blocks + (["Transcript\n" + said] if said else []))


Ask = Callable[[str, int, int], str]  # one piece, its number and how many there are


def write(lines: Sequence[Line], ask: Ask, sum_up: Callable[[List[str]], str], room: int,
          names: Sequence[str] = (), stop: Optional[threading.Event] = None) -> Optional[Dict[str, Any]]:
    """Notes from what was heard. None when it was stopped."""
    pieces = parts(lines, room)
    read_so_far = []
    for number, piece in enumerate(pieces, 1):
        if stop is not None and stop.is_set():
            return None
        read_so_far.append(read(ask(piece, number, len(pieces)), lines, names))
    notes = join(read_so_far)
    if len(pieces) > 1:
        whole = read(sum_up([one["gist"] for one in read_so_far if one["gist"]]), lines, names)
        notes.update({key: whole[key] for key in ("title", "gist") if whole[key]})
    return notes
