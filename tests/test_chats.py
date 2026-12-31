"""Conversations that can be opened again, and questions about meetings."""

import sqlite3
import threading
import time

import mock_provider
import pytest
from test_interface import app, open_dash, shown, spin  # noqa: F401
from test_notes import SAID, WROTE
from PySide6.QtCore import QCoreApplication, QEvent

from dash_app.core import keys
from dash_app.engine import minutes
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.meetings import WRITTEN, Meetings
from dash_app.engine.session import Session

READY = {"app.welcomed": True, "app.seen_edition": "meetings", "app.reduce_motion": True}


def keep(meetings, title="Budget for the spring campaign", began=None, own=False, whole=False):
    ident = meetings.begin(began or time.time() - 3600)
    notes = minutes.read(WROTE, SAID)
    if whole:
        notes["lines"] = [{"at": line.at, "who": line.who, "text": line.text} for line in SAID]
    meetings.keep(ident, WRITTEN, notes, title=title, own=own, lasted=600)
    return ident


def sent():
    return str(mock_provider.Handler.requests[-1]["body"])


@pytest.fixture
def talk(settings):
    """Asks a typed question and waits. Gives what came of it."""
    keys.put("groq", "mock-good-key")
    done, heard = threading.Event(), []

    def emit(name, value):
        if name in ("answered", "failed"):
            heard.append(value)
            done.set()

    meetings = Meetings()
    session = Session(settings, Library(None), History(), None, emit, meetings)

    def ask(text, **more):
        done.clear()
        session.ask(text, source="typed", **more)
        assert done.wait(8)
        return heard[-1]

    ask.session, ask.meetings = session, meetings
    yield ask
    meetings.close()


def test_a_conversation_can_be_taken_up_again(talk):
    session, history = talk.session, talk.session.history
    talk("What is a queue?")
    talk("And a stack?")
    first = session.chat
    session.start_fresh()
    talk("Why is the sky blue?")
    assert session.chat != first
    chats = history.chats()
    assert [title for _chat, _newest, title, _used in chats] == ["Why is the sky blue?", "What is a queue?"]
    entries = session.carry_on(chats[1][1])
    assert [one.question for one in entries] == ["What is a queue?", "And a stack?"] and session.chat == first
    talk("Which is faster?")
    assert "And a stack?" in sent() and "sky blue" not in sent()
    assert [one.question for one in history.conversation(chats[1][1])][-1] == "Which is faster?"


def test_an_answer_from_before_there_were_conversations_begins_one(talk):
    history = talk.session.history
    old, other = history.add("typed", "What is a van?", "A car.", "groq", 1.0), history.add("typed", "What is a bus?", "A car.", "groq", 1.0)
    history.add("practice", "Tell me about you", "WORKED: all", "groq", 1.0)
    assert [newest for _chat, newest, _title, _used in history.chats()] == [other, old]
    assert [one.question for one in talk.session.carry_on(old)] == ["What is a van?"]
    talk("And a lorry?")
    assert [one.question for one in history.conversation(old)] == ["What is a van?", "And a lorry?"]
    assert len(history.chats()) == 2 and talk.session.carry_on(999) == []


def test_an_older_file_gets_the_new_column(tmp_path):
    path = tmp_path / "old.db"
    history = History(path)
    history.add("typed", "What is a van?", "A car.", "groq", 1.0)
    history.close()
    with sqlite3.connect(path) as database:
        database.execute("ALTER TABLE answers DROP COLUMN chat")
    database.close()
    history = History(path)
    assert history.find()[0].chat == 0 and history.chats()[0][2] == "What is a van?"
    history.close()


def test_a_question_about_all_meetings_is_answered_from_the_notes(talk):
    keep(talk.meetings)
    keep(talk.meetings, title="Hiring")
    told = talk("What do I still have to do?")
    assert "Call the printer" in sent() and "Hiring" in sent() and told["used"] == ["the notes of 2 meetings"]
    talk("What is a queue?")
    assert "notes of their own meetings" not in sent()
    talk("What about the printer?", scope=("meetings", 0))
    assert "Call the printer" in sent()


def test_a_question_about_one_meeting_gets_its_transcript(talk):
    ident = keep(talk.meetings, whole=True)
    keep(talk.meetings, title="Hiring")
    told = talk("What about the weather?", scope=("meeting", ident))
    assert "Nice weather today" in sent() and "Hiring" not in sent() and told["used"] == ["Budget for the spring campaign"]


def test_notes_that_stayed_at_home_are_not_sent_to_a_company(talk):
    ident = keep(talk.meetings, own=True)
    before = len(mock_provider.Handler.requests)
    assert talk("What did I promise?", scope=("meeting", ident))["problem"].kind == "private"
    assert len(mock_provider.Handler.requests) == before
    talk("What did we decide last time?")  # Dash only thinks that this is about a meeting, so it goes on without them
    assert "printer" not in sent()


def test_without_meetings_dash_says_so(talk):
    assert talk("What did I promise?", scope=("meetings", 0))["problem"].kind == "no_notes"


def test_a_long_transcript_keeps_what_fits_the_question():
    notes = {"lines": [{"at": n, "who": "", "text": "The printer wants the money on Monday." if n == 150 else f"Sentence number {n} is about nothing much."}
                       for n in range(300)]}
    part = minutes.excerpt(notes, "When does the printer want the money?", 600)
    assert "money on Monday" in part and len(part) <= 600 and "number 151" in part
    assert minutes.excerpt(notes, "printer", 10 ** 6) == minutes.transcript(notes)


def items(dash):
    """Everything that is drawn in the main window, top to bottom."""
    def every(item):
        yield item
        for child in item.childItems():
            yield from every(child)

    return list(every(dash.window.contentItem()))


@pytest.fixture
def chat(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)

    def ask(text):
        dash.live.ask(text)
        assert spin(app, lambda: (dash.live.turn or {}).get("question") == text and dash.live.turn["status"] == "done")

    dash.say = ask
    return dash


def test_the_chat_shows_every_answer_and_opens_earlier_ones(chat, app):  # noqa: F811
    chat.window.setProperty("page", "ask")
    chat.say("What is a queue?")
    chat.say("And a stack?")
    def lines():
        QCoreApplication.sendPostedEvents(None, QEvent.DeferredDelete)  # the page that was left goes, as in the running app
        return [one.property("number") for one in items(chat) if one.property("number") is not None and one.property("current") is not None]

    assert spin(app, lambda: lines() == chat.live.thread and len(lines()) == 2)
    chat.live.clear()
    chat.say("Why is the sky blue?")
    assert spin(app, lambda: len(chat.past.chats) == 2 and lines() == chat.live.thread and len(lines()) == 1)
    assert chat.live.carry_on(chat.past.chats[1]["id"]) and spin(app, lambda: lines() == chat.live.thread and len(lines()) == 2)
    assert chat.live.read(lines()[0])["question"] == "What is a queue?"
    assert chat.live.chat == chat.past.chats[1]["chat"]


def test_the_answer_window_stays_away_while_someone_chats(chat, app):  # noqa: F811
    chat.window.setProperty("page", "ask")
    chat.overlay.setProperty("chatting", True)
    chat.say("What is a queue?")
    assert not chat.overlay.property("open")
    chat.overlay.setProperty("chatting", False)
    chat.say("And a stack?")
    assert chat.overlay.property("open")


def test_a_deleted_chat_goes_as_a_whole_and_comes_back(chat, app):  # noqa: F811
    chat.window.setProperty("page", "ask")
    chat.say("What is a queue?")
    chat.say("And a stack?")
    assert spin(app, lambda: len(chat.past.chats) == 1 and len(chat.past.items) == 2)
    ids = [one["id"] for one in chat.past.items]
    chat.past.remove_chat(ids[0])
    assert spin(app, lambda: not chat.past.items and not chat.live.thread) and chat.past.chats == []
    for ident in ids:
        chat.past.undo(ident)
    assert spin(app, lambda: len(chat.past.items) == 2) and len(chat.past.chats) == 1


def test_the_window_goes_back_only_as_far_as_was_chosen(chat):
    chat.settings.set("overlay.cards", 2)
    for text in ("One?", "Two?", "Three?"):
        chat.say(text)
    assert len(chat.live.thread) == 3 and len(chat.live.kept) == chat.live.count == 2
    chat.live.move(-1)
    chat.live.move(-1)
    assert chat.live.index == 0 and chat.live.turn["question"] == "Two?"


def test_a_meeting_opens_as_a_page_and_can_be_asked_about(chat, app):  # noqa: F811
    from dash_app.ui.shell import call

    began = time.time() - 3600
    ident = keep(chat.session.notes.meetings, began=began, whole=True)
    chat.session.history.add("voice", "How would you split it?", "Two thirds online.", "groq", 1.0)
    with chat.session.history._lock, chat.session.history._db as database:
        database.execute("UPDATE answers SET asked=?", (began + 60,))
    chat.notes.refresh()
    call(chat.window, "open", f"meetings.{ident}")
    page = lambda: [one for one in shown(chat, "Meeting_QML") if one.property("tab")]  # noqa: E731
    assert spin(app, lambda: bool(page())) and chat.window.property("page") == "meetings"
    assert chat.window.property("section") == "general"
    words = lambda: [one.property("text") for one in items(chat) if one.isVisible()]  # noqa: E731
    page()[0].setProperty("tab", "transcript")
    assert spin(app, lambda: any("cancel the second order" in str(one) and str(one).startswith("You: ") for one in words()))
    page()[0].setProperty("tab", "answers")
    assert spin(app, lambda: "How would you split it?" in words())
    call(page()[0], "ask", "What did I promise?")
    assert spin(app, lambda: (chat.live.turn or {}).get("status") == "done") and chat.window.property("page") == "ask"
    assert chat.live.scope["id"] == ident and "Nice weather today" in sent()
    chat.live.clear()
    assert chat.live.scope["kind"] == "all"


def test_the_last_chat_is_still_there_after_a_restart(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    first = open_dash(READY)
    first.live.ask("What is a queue?")
    assert spin(app, lambda: (first.live.turn or {}).get("status") == "done")
    chat = first.live.chat
    again = open_dash(READY)
    assert again.live.thread == []
    again.window.setProperty("page", "ask")
    assert spin(app, lambda: len(again.live.thread) == 1) and again.live.chat == chat
    again.live.clear()
    again.window.setProperty("page", "practice")
    again.window.setProperty("page", "ask")
    spin(app, lambda: False, 0.3)
    assert again.live.thread == []  # a new chat stays new


def test_a_search_also_finds_what_was_said(chat):
    first, second = keep(chat.session.notes.meetings, whole=True), keep(chat.session.notes.meetings, title="Hiring")
    chat.notes.refresh()
    assert chat.notes.matching("nice WEATHER") == [first] and chat.notes.matching("hiring") == [second]
    assert set(chat.notes.matching("mia printer")) == {first, second} and chat.notes.matching("nothing like this") == []
    assert len(chat.notes.lines(first)) == len(SAID) and chat.notes.lines(second) == []
    assert all("whole" not in one for one in chat.notes.items)  # the list stays light
