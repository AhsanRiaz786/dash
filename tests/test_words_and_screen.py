"""The names Dash expects to hear, and the picture that goes with a question about the screen."""

import threading

import pytest

from dash_app.core import keys
from dash_app.engine import vocabulary
from dash_app.engine.answers import Answer
from dash_app.engine.errors import AnswerError
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.session import _POINTS, Session

PICTURE = ("image/png", "QUJD")


def test_the_own_list_is_read_as_written():
    assert vocabulary.written("Okonkwo, Wexford Ward;\n apixaban ,, Okonkwo") == ["Okonkwo", "Wexford Ward", "apixaban"]
    assert len(vocabulary.written(",".join(map(str, range(99))))) == vocabulary.MOST_OWN
    assert vocabulary.sentence([]) == ""
    assert vocabulary.sentence(["Okonkwo"]) == "We are talking about Okonkwo."


def test_names_are_found_and_common_words_are_not():
    text = ("Work Experience\nThe team at Nordhavn moved to PostgreSQL in March. Later Nordhavn asked Mirela for an "
            "HbA1c report, and the Report went to Mirela on Monday.")
    found = vocabulary.found([text])
    assert set(found) == {"Nordhavn", "PostgreSQL", "Mirela", "HbA1c"}
    assert len(vocabulary.found([" ".join(f"met Name{letter}x" for letter in "abcdefghijklmnopqrstuvwxyz")])) \
        == vocabulary.MOST_FOUND


@pytest.fixture
def session(settings):
    keys.put("groq", "mock-good-key")
    return Session(settings, Library(None), History(), None, lambda *_: None)


def test_the_recogniser_hears_about_changes(session, settings):
    settings.set("audio.words", "Okonkwo, apixaban")
    settings.set("profile.goal", "A talk with Nordhavn about prices")
    session._expect()
    assert session.transcriber.hint == "We are talking about Nordhavn, Okonkwo and apixaban."
    settings.set("audio.learn", False)
    session._expect()
    assert session.transcriber.hint == "We are talking about Okonkwo and apixaban."


@pytest.mark.parametrize("text", ["What does this chart show?", "What is wrong with that piece of code on the screen?",
                                  "Can you explain the diagram?", "What do you see here?", "Why does this query fail?"])
def test_questions_about_the_screen(text):
    assert _POINTS.search(text)


@pytest.mark.parametrize("text", ["Tell me about yourself.", "How does the query planner work?", "What is a hash table?",
                                  "How would you handle the error rate?", "Why do you want this role?"])
def test_other_questions_take_no_picture(text):
    assert not _POINTS.search(text)


def asked(session, text, source="voice", fail=None, look=lambda: PICTURE):
    """Ask, and return what went to the model each time: the purpose and the picture."""
    calls, done, told = [], threading.Event(), {}

    def ask(build, purpose, _show, _cancel):
        calls.append((purpose, build(False)[-1].image))
        if fail and purpose == "image":
            raise AnswerError(fail, "")
        return Answer("Fine.", "groq", 0.1)

    def emit(name, value):
        if name in ("answered", "failed"):
            told.update(value, name=name)
            done.set()

    session.answerer.ask, session._emit, session.look = ask, emit, look
    session._about_the_person = lambda _text: False
    session.ask(text, personal=False, source=source)
    assert done.wait(5)
    return calls, told


def test_nothing_is_seen_unless_it_is_switched_on(session):
    assert asked(session, "What does this chart show?")[0] == [("voice", None)]


def test_a_picture_goes_only_with_a_spoken_question_about_the_screen(session, settings):
    settings.set("screen.look", True)
    calls, told = asked(session, "What does this chart show?")
    assert calls == [("image", PICTURE)] and told["saw"] and "picture" not in told
    assert asked(session, "What is a hash table?")[0] == [("voice", None)]
    assert asked(session, "What does this chart show?", source="typed")[0] == [("voice", None)]


def test_a_model_without_eyes_answers_from_the_words(session, settings):
    settings.set("screen.look", True)
    calls, told = asked(session, "What does this chart show?", fail="rejected")
    assert calls == [("image", PICTURE), ("voice", None)] and told["unseen"] and "saw" not in told
    calls, told = asked(session, "What does this chart show?", fail="bad_key")
    assert len(calls) == 1 and told["name"] == "failed"


def test_without_a_picture_the_words_are_enough(session, settings):
    settings.set("screen.look", True)
    calls, told = asked(session, "What does this chart show?", look=lambda: None)
    assert calls == [("voice", None)] and told["unseen"]

    def broken():
        raise OSError
    calls, told = asked(session, "What does this chart show?", look=broken)
    assert calls == [("voice", None)] and told["name"] == "answered"
