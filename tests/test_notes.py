"""Notes of a meeting: what counts as a task, where each entry comes from, and what is kept."""

import threading
import time

import pytest

from dash_app.core import keys
from dash_app.engine import minutes
from dash_app.engine.answers import Answer
from dash_app.engine.errors import AnswerError
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.meetings import HEARD, WRITTEN, Meetings
from dash_app.engine.minutes import ME, Line
from dash_app.engine.session import Session

SAID = [Line(0, "", "Welcome everybody, let us talk about the budget for the spring campaign."),
        Line(9, "", "We keep the total the same and move a part of it from print to online ads."),
        Line(20, "", "Mia, can you send the new split by Friday?"),
        Line(26, ME, "I will call the printer tomorrow and cancel the second order."),
        Line(40, "", "Who talks to the designers? We need to find that out."),
        Line(52, "", "Nice weather today, by the way.")]
WROTE = """TITLE: Budget for the spring campaign
GIST: The total stays the same, and part of it moves to online ads.
TASK: Mia | by Friday | Send the new split | 2
TASK: ME | tomorrow | Call the printer and cancel the second order | 3
TASK: Tom | Monday | Book a hotel in Lisbon for everybody | 1
DECISION: Move a part of the budget from print to online ads | 5
OPEN: Who talks to the designers? | 4
Anything else is ignored."""


def test_entries_are_tied_to_what_was_said():
    notes = minutes.read(WROTE, SAID)
    mia, me, tom = notes["tasks"]
    assert (mia["who"], mia["due"], mia["mine"], mia["sure"]) == ("Mia", "by Friday", False, True)
    assert (me["who"], me["due"], me["mine"], me["line"]) == ("", "tomorrow", True, 3)
    assert (tom["sure"], tom["line"], tom["due"]) == (False, -1, "")   # nobody said that
    assert notes["decisions"][0]["line"] == 1                          # the wrong line was put right
    assert notes["open"][0]["sure"]


def test_a_name_of_the_person_makes_it_theirs():
    assert minutes.read("TASK: Mia | - | Send the new split | 2", SAID, ["mia"])["tasks"][0]["mine"]
    assert not minutes.read("TASK: - | - | Send the new split | 2", SAID)["tasks"][0]["mine"]


def test_a_day_nobody_said_is_left_out():
    assert minutes.read("TASK: Mia | by Tuesday | Send the new split | 2", SAID)["tasks"][0]["due"] == ""


def test_the_echo_of_the_speakers_is_left_out():
    lines = minutes.tidy([Line(1, "", "Can you send the new split by Friday?"), Line(1.4, ME, "can you send the new split by friday"),
                          Line(9, ME, "Yes, I will send it on Thursday.")])
    assert [(line.who, line.text) for line in lines] == [("", "Can you send the new split by Friday?"), (ME, "Yes, I will send it on Thursday.")]


def test_long_meetings_go_in_pieces_and_nothing_is_lost():
    lines = [Line(n * 20, "", f"Sentence number {n} about something.") for n in range(300)]
    pieces = minutes.parts(lines, 2000)
    assert len(pieces) > 3 and all(len(piece) <= 2100 for piece in pieces)
    assert sum(piece.count("\n") for piece in pieces) == 300


def test_each_entry_shows_the_sentence_behind_it():
    line = Line(10, "", "That is settled then. Mia, can you send the new split by Friday? Thank you.")
    said = minutes.read("TASK: Mia | Friday | Send the new split | 0", [line])["tasks"][0]["said"]
    assert said["text"] == "Mia, can you send the new split by Friday?" and 11 < said["at"] < 13


def test_everything_that_was_said_stays_only_when_it_is_wanted(taker, settings):
    for wanted in (False, True):
        settings.set("notes.text", wanted)
        replies(taker, WROTE)
        say(taker)
        ident = taker.finish()
        settle(taker)
        notes = str(taker.meetings.get(ident).notes)
        assert ("Nice weather" in notes) == wanted


def test_a_text_to_paste():
    text = minutes.as_text("Budget", minutes.read(WROTE, SAID))
    assert "- Me: Call the printer and cancel the second order (tomorrow)" in text and "[check this]" in text
    assert "Transcript" not in minutes.as_text("Budget", minutes.read(WROTE, SAID), whole=True), "nothing was kept"


def test_a_file_holds_the_notes_and_the_transcript(tmp_path):
    from types import SimpleNamespace

    from PySide6.QtCore import QUrl

    from dash_app.ui.bridge.notes import Notes

    meetings = Meetings(tmp_path / "meetings.db")
    notes = {**minutes.read(WROTE, SAID), "lines": [{"at": 65, "who": minutes.ME, "text": "I will call them."}, {"at": 70, "who": "", "text": "Thank you, é."}]}
    ident = meetings.begin(time.time())
    meetings.keep(ident, WRITTEN, notes, title="Budget", own=True)
    bridge = Notes(meetings, SimpleNamespace(taking=False, talk=None, current=0, writing={}, problems={}))
    target = tmp_path / "Budget.txt"
    assert bridge.save(ident, QUrl.fromLocalFile(str(target)))
    text = target.read_text(encoding="utf-8")
    assert text.index("Tasks") < text.index("Transcript") and text.rstrip().endswith("1:05  You: I will call them.\n1:10  Thank you, é.")
    assert bridge.transcript(ident) in text and "Transcript" not in bridge.text(ident)
    assert not bridge.save(ident, QUrl.fromLocalFile(str(tmp_path / "missing" / "Budget.txt")))
    assert not bridge.save(ident + 1, QUrl.fromLocalFile(str(target)))
    meetings.close()


@pytest.fixture
def taker(settings):
    keys.put("groq", "mock-good-key")
    settings.set("notes.on", True)
    settings.set("notes.voice", False)
    told = []
    meetings = Meetings()
    session = Session(settings, Library(None), History(), None, lambda *one: told.append(one), meetings)
    session.notes.told = told
    session.notes.wait = lambda stop, seconds: False
    yield session.notes
    meetings.close()


def say(taker, lines=SAID):
    taker.follow(lambda: False)
    for line in lines:
        taker.talk.hear(line.text, 0, line.who)


def settle(taker):
    end = time.monotonic() + 8
    while taker.writing and time.monotonic() < end:
        time.sleep(0.01)
    assert not taker.writing


def replies(taker, *many):
    many = list(many)

    def ask(build, purpose, _show, _cancel=None):
        assert purpose == "notes"
        build(False)
        one = many.pop(0)
        if isinstance(one, Exception):
            raise one
        return Answer(one, "groq", 1.0)

    taker._answerer.ask = ask
    return many


def test_a_meeting_becomes_notes(taker):
    replies(taker, WROTE)
    say(taker)
    ident = taker.finish()
    settle(taker)
    one = taker.meetings.get(ident)
    assert (one.state, one.title) == (WRITTEN, "Budget for the spring campaign")
    assert "said" not in one.notes
    assert ("noted", {"id": ident, "title": one.title, "mine": 1}) in taker.told
    taker.meetings.done(ident, 1, True)
    assert taker.meetings.get(ident).notes["tasks"][1]["done"]


def test_a_limit_is_waited_out(taker):
    left = replies(taker, AnswerError("limit", "Too many"), WROTE)
    say(taker)
    ident = taker.finish()
    settle(taker)
    assert not left and taker.meetings.get(ident).state == WRITTEN


def test_what_was_heard_stays_until_the_notes_are_there(taker):
    replies(taker, AnswerError("offline", "No internet"), WROTE)
    say(taker)
    ident = taker.finish()
    settle(taker)
    assert taker.meetings.get(ident).state == HEARD and taker.problems[ident].kind == "offline"
    taker.write(ident)
    settle(taker)
    assert taker.meetings.get(ident).state == WRITTEN and not taker.problems


def test_a_deleted_meeting_does_not_come_back(taker):
    go = threading.Event()

    def ask(*_all):
        go.wait(5)
        return Answer(WROTE, "groq", 1.0)

    taker._answerer.ask = ask
    say(taker)
    ident = taker.finish()
    taker.drop(ident)
    taker.meetings.remove(ident)
    go.set()
    settle(taker)
    assert taker.meetings.list() == []


def test_hardly_a_word_is_no_meeting(taker):
    say(taker, SAID[-1:])
    assert taker.finish() == 0 and taker.meetings.list() == []


def test_switching_it_off_ends_the_meeting(taker, settings):
    replies(taker, WROTE)
    say(taker)
    settings.set("notes.on", False)
    taker.follow(lambda: False)
    settle(taker)
    assert not taker.taking and len(taker.meetings.list()) == 1


def test_a_microphone_that_is_missing_does_not_stop_the_notes(taker, settings):
    settings.set("notes.voice", True)

    def none():
        raise OSError("no microphone")

    taker.make_microphone = none
    say(taker)
    assert taker.taking and taker.talk.alone


def test_a_private_meeting_stays_with_the_own_machine(taker):
    ident = taker.meetings.begin(time.time())
    taker.meetings.keep(ident, WRITTEN, minutes.read(WROTE, SAID), title="Budget", own=True)
    assert taker.meetings.facts(own=False) == []
    texts = [text for text, _title, _began in taker.meetings.facts(own=True)]
    assert "Task: Send the new split (Mia), by Friday" in texts and not any("Lisbon" in text for text in texts)
