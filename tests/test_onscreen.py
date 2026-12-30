"""Names from the screen: read a few times, kept only while Dash listens, and never without the switch."""

from __future__ import annotations

import threading
import time

import pytest

from dash_app.core.settings import Settings
from dash_app.engine import errors, onscreen, prompts
from dash_app.engine.onscreen import OnScreen, read


class _Model:
    def __init__(self, answer="Ayesha Khan\nFinlytix"):
        self.answer, self.asked = answer, []

    def ask(self, build, purpose, _show, _cancel):
        self.asked.append((build, purpose))
        if isinstance(self.answer, Exception):
            raise self.answer
        return type("Answer", (), {"text": self.answer})


@pytest.fixture
def looking(private_home, monkeypatch):
    settings, model, screen = Settings(), _Model(), {"shows": "one"}
    looks = []

    def look():
        looks.append(threading.current_thread().name)
        return ("image/png", screen["shows"]) if screen["shows"] else None

    one = OnScreen(settings, model, look)
    one.settings, one.model, one.screen, one.looks = settings, model, screen, looks

    def again(spoken=True):
        one._next = min(one._next, time.monotonic()) or 0.0
        one.follow(spoken)
        if one._thread:
            one._thread.join(3)

    one.again = again
    one.begin()
    return one


def test_only_names_are_taken_from_the_answer():
    assert read("- Ayesha Khan\n2. Finlytix\n* `Q4 forecast`\nAyesha Khan\n") == ["Ayesha Khan", "Finlytix", "Q4 forecast"]
    assert read("NONE") == [] and read("I can see a list of people who work on this project.") == []
    assert read("42\n--\n") == []
    assert len(read("\n".join(f"Name{n}" for n in range(60)))) == onscreen.MOST


def test_nothing_is_looked_at_without_the_switch(looking):
    looking.again()
    assert not looking.looks and not looking.model.asked and looking.names == []


def test_the_names_are_learned_in_the_background(looking):
    looking.settings.set("audio.context", True)
    looking.again()
    assert looking.names == ["Ayesha Khan", "Finlytix"] and looking.looks == ["on-screen"]
    messages, purpose = looking.model.asked[0]
    assert purpose == "image" and messages[-1].image == ("image/png", "one")


def test_the_same_picture_is_sent_once(looking):
    looking.settings.set("audio.context", True)
    looking.again()
    looking.again()
    assert len(looking.looks) == 2 and len(looking.model.asked) == 1
    looking.screen["shows"], looking.model.answer = "two", "Nordhavn"
    looking.again()
    assert looking.names == ["Nordhavn", "Ayesha Khan", "Finlytix"]  # what was there may still be talked about


def test_no_picture_is_taken_while_nobody_talks(looking):
    looking.settings.set("audio.context", True)
    looking.again()
    looking.screen["shows"] = "two"
    looking.again(spoken=False)
    assert len(looking.looks) == 1


def test_a_model_that_reads_no_pictures_does_no_harm(looking):
    looking.settings.set("audio.context", True)
    looking.model.answer = errors.offline("Groq")
    looking.again()
    assert looking.names == [] and looking._wait > onscreen._FIRST


def test_the_names_go_with_the_meeting_and_with_the_switch(looking):
    looking.settings.set("audio.context", True)
    looking.again()
    looking.settings.set("audio.context", False)
    looking.follow(True)
    assert looking.names == []
    looking.settings.set("audio.context", True)
    looking.again()
    looking.begin()
    assert looking.names == []


def test_the_answer_hears_which_names_may_be_misspelled():
    ask = lambda names: prompts.question("What does Aisha need?", personal=False, passages=[], about="", history=[],
                                         style="spoken", length="short", names=names)[0].text
    assert "Ayesha, Finlytix" in ask(["Ayesha", "Finlytix"]) and "sounds like it" in ask(["Ayesha"])
    assert "spelled wrong" not in ask([])
