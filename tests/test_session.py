"""The listening path with stand-ins for the sound card and the large models."""

import threading
import time

import numpy as np
import pytest

from dash_app.core import keys
from dash_app.engine import session as session_module
from dash_app.engine.errors import AnswerError
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.session import Session
from dash_app.engine.sound import BLOCK, Converter, loudness
from dash_app.engine.sources import AudioError, Source
from dash_app.engine.speech import Segmenter
from dash_app.engine.transcribe import tidy


class Script(Source):
    """Plays a list of utterances; each block carries its number as its value."""

    label = "Script"

    def __init__(self, count, error=None):
        self.count, self.error, self.stopped = count, error, False

    def start(self, on_block):
        if self.error:
            raise self.error
        for number in range(1, self.count + 1):
            for _ in range(20):
                on_block(np.full(BLOCK, number / 10, np.float32))
            for _ in range(25):
                on_block(np.zeros(BLOCK, np.float32))

    def stop(self):
        self.stopped = True


class LevelDetector:
    def probability(self, block):
        return 0.95 if block.max() > 0.05 else 0.0


@pytest.fixture
def make(settings, monkeypatch):
    keys.put("groq", "mock-good-key")
    settings.set("question.pause", 0.3)
    monkeypatch.setattr(session_module, "Detector", LevelDetector)

    def build(lines, labels, error=None):
        events, done = [], threading.Event()

        def emit(name, value):
            events.append((name, value))
            if name in ("answered", "ignored", "failed", "problem", "waiting"):
                done.set()

        session = Session(settings, Library(None), History(), None, emit)
        source = Script(len(lines), error)
        session.make_source = lambda *_: source
        session.warm_up = lambda: None
        session._question = lambda text, personal, *_: [
            session_module.prompts.Message("system", ""), session_module.prompts.Message("user", text)]
        session.transcriber.text = lambda audio, _s: lines[int(round(audio.max() * 10)) - 1]
        session._classifier = type("C", (), {
            "classify": lambda _self, text: labels.get(text, ("noise", 99.0))})()
        return session, events, done, source
    yield build


def names(events):
    return [name for name, _ in events if name not in ("level", "partial")]


def test_a_question_is_heard_answered_and_kept(make):
    session, events, done, source = make(["What is a hash table?"],
                                         {"What is a hash table?": ("technical_question", 99.0)})
    session.start()
    assert done.wait(6)
    session.stop()
    order = names(events)
    assert order[:3] == ["state", "source", "state"] and "heard" in order
    assert order.index("asked") < order.index("answered")
    assert session.history.find()[0].question == "What is a hash table?"
    assert len(session.memory) == 1 and source.stopped and session.state == "off"


def test_chatter_before_a_question_is_dropped(make):
    session, events, done, _ = make(["Let me share my screen.", "What is TCP?"],
                                    {"What is TCP?": ("technical_question", 90.0)})
    session.start()
    assert done.wait(6)
    session.stop()
    assert dict(events)["asked"]["question"] == "What is TCP?"


def test_noise_and_doubtful_questions_are_ignored(make):
    session, events, done, _ = make(["Maybe a question"],
                                    {"Maybe a question": ("technical_question", 40.0)})
    session.start()
    assert done.wait(6)
    session.stop()
    assert "ignored" in names(events) and "asked" not in names(events)


def test_can_wait_for_the_person_to_ask(make, settings):
    settings.set("answer.auto", False)
    session, events, done, _ = make(["What is TCP?"], {"What is TCP?": ("technical_question", 90.0)})
    session.start()
    assert done.wait(6)
    session.stop()
    assert "waiting" in names(events) and "asked" not in names(events)


def test_a_missing_device_is_explained_and_dash_can_start_again(make):
    session, events, done, _ = make([], {}, AudioError("No device", "Plug one in"))
    session.start()
    assert done.wait(6)
    time.sleep(0.1)
    assert dict(events)["problem"].fix == "Plug one in"
    assert session.state == "off" and not session.running


def test_a_failed_answer_is_reported_and_not_saved(make):
    keys.put("groq", "mock-bad-key")
    session, events, done, _ = make([], {})
    session.ask("What is TCP?")
    assert done.wait(6)
    assert dict(events)["failed"]["problem"].kind == "bad_key"
    assert session.history.find() == [] and len(session.memory) == 0


def test_private_mode_saves_nothing(make, settings):
    settings.set("history.save", False)
    session, _events, done, _ = make([], {})
    session.ask("What is TCP?")
    assert done.wait(6)
    assert session.history.find() == []


def test_missing_models_are_explained(settings):
    session = Session(settings, Library(None), History(), None, lambda *_: None)
    with pytest.raises(AnswerError) as caught:
        session.warm_up()
    assert caught.value.kind == "no_models"


def test_segmenter_ignores_clicks_and_keeps_the_start():
    segmenter = Segmenter(LevelDetector())
    loud, quiet = np.ones(BLOCK, np.float32), np.zeros(BLOCK, np.float32)
    assert [segmenter.feed(b) for b in [quiet] * 20 + [loud] + [quiet] * 40] == [None] * 61
    pieces = [segmenter.feed(b) for b in [quiet] * 20 + [loud] * 20 + [quiet] * 30]
    audio = next(piece for piece in pieces if piece is not None)
    assert audio[0] == 0 and audio.max() == 1  # quiet lead-in is included


@pytest.mark.parametrize("rate,channels", [(16_000, 1), (44_100, 2), (48_000, 2), (48_000, 1)])
def test_converter_keeps_pitch_and_length(rate, channels):
    seconds = np.arange(rate * 2) / rate
    tone = np.sin(2 * np.pi * 440 * seconds).astype(np.float32)
    data = np.repeat(tone[:, None], channels, axis=1)
    converter, blocks = Converter(rate, channels), []
    for start in range(0, len(data), 1000):
        blocks += converter.feed(data[start:start + 1000])
    out = np.concatenate(blocks)
    assert abs(len(out) - 32_000) <= BLOCK + 40
    peak = np.fft.rfft(out[:16_000]).__abs__().argmax()
    assert peak == 440 and 0.9 < out.max() < 1.05


def test_converter_removes_sound_that_would_fold_back():
    tone = np.sin(2 * np.pi * 15_000 * np.arange(48_000) / 48_000).astype(np.float32)
    out = np.concatenate(Converter(48_000, 1).feed(tone))
    assert np.abs(out[200:]).max() < 0.02


def test_loudness_and_tidying():
    assert loudness(np.zeros(BLOCK)) == 0 and loudness(np.ones(BLOCK)) == 1
    assert tidy("  what is a mute ex ") == "what is a mutex"
    assert tidy("Tell me some more about caching") == "Tell me some more about caching"
    assert tidy("Thanks for watching!") == tidy("um okay") == tidy("go on " * 9) == ""


def test_a_quiet_input_is_mentioned_until_something_is_heard(make, monkeypatch):
    monkeypatch.setattr(session_module, "_QUIET_SECONDS", 0.3)
    session, events, _done, _ = make([], {})
    session.start()
    deadline = time.monotonic() + 4
    while ("silent", True) not in events and time.monotonic() < deadline:
        time.sleep(0.02)
    session._receive(np.ones(BLOCK, np.float32))
    while ("silent", False) not in events and time.monotonic() < deadline:
        time.sleep(0.02)
    session.stop()
    assert [value for name, value in events if name == "silent"] == [True, False]


def test_stopping_while_the_files_load_never_listens(make):
    session, events, _done, source = make([], {})
    loading, go_on = threading.Event(), threading.Event()
    session.warm_up = lambda: (loading.set(), go_on.wait(3))
    session.start()
    assert loading.wait(3)
    listener = session._thread
    stopper = threading.Thread(target=session.stop)
    stopper.start()
    time.sleep(0.05)
    go_on.set()
    stopper.join(5)
    listener.join(5)
    assert session.state == "off" and ("state", "listening") not in events


def test_only_the_answer_that_is_stopped_stops(make):
    keys.put("groq", "mock-slow-key")
    session, events, done, _ = make([], {})
    started = time.monotonic()
    session.ask("First?")
    session.ask("Second?")
    session.cancel_answer(1)
    assert ("cancelled", 1) in events and time.monotonic() - started < 1  # without waiting
    assert done.wait(12)
    assert [value["id"] for name, value in events if name == "answered"] == [2]
    assert [entry.question for entry in session.history.find()] == ["Second?"]


def test_starting_fresh_lasts_after_a_restart(make, settings):
    session, _events, done, _ = make([], {})
    session.ask("What is TCP?")
    assert done.wait(6)
    resumed = Session(settings, Library(None), session.history, None, lambda *_: None)
    assert len(resumed.memory) == 1
    session.start_fresh()
    again = Session(settings, Library(None), session.history, None, lambda *_: None)
    assert len(session.memory) == len(again.memory) == 0 and len(session.history.find()) == 1


def test_about_you_goes_only_with_questions_about_you(settings):
    settings.set("profile.about", "I keep bees.")
    session = Session(settings, Library(None), History(), None, lambda *_: None)

    def sent(text):
        return "bees" in session._question(text, None)[0].text

    assert sent("Tell me about yourself.") and sent("What is your biggest weakness?")
    assert not sent("What is a hash table?") and not sent("How would you sort a list?")


def test_a_follow_up_is_about_the_answer_that_shows(settings):
    session = Session(settings, Library(None), History(), None, lambda *_: None)
    session.memory.add("Old question", "Old answer")
    session.memory.add("New question", "New answer")
    asked = session._question("Make it shorter", None, ("Old question", "Old answer"))
    assert [m.text for m in asked][-3:-1] == ["Old question", "Old answer"]
    session.memory.forget("New answer")
    assert "New answer" not in [m.text for m in session._question("And now?", None)]


def test_an_answer_that_cannot_be_saved_is_still_shown(make):
    session, events, done, _ = make([], {})
    session.history.close()  # every write fails from now on
    session.ask("What is a hash table?", source="typed")
    assert done.wait(5)
    name, value = [event for event in events if event[0] != "partial"][-1]
    assert name == "answered" and not value["kept"] and value["answer"].text


def test_a_new_sensitivity_counts_at_once(make, settings):
    session, _events, done, _ = make(["What is a hash table?"], {"What is a hash table?": ("technical", 90.0)})
    seen = []
    original = Segmenter.set_sensitivity
    Segmenter.set_sensitivity = lambda self, value: (seen.append(value), original(self, value))[1]
    try:
        settings.set("audio.sensitivity", 80)
        session.start()
        assert done.wait(5)
    finally:
        session.stop()
        Segmenter.set_sensitivity = original
    assert seen[-1] == 80


def test_cancelling_shows_at_once_and_a_new_start_counts(make):
    session, _events, _done, _source = make([], {})
    loading = threading.Event()
    session.warm_up = lambda: loading.wait(5)
    session.start()
    while session.state != "starting":
        time.sleep(0.01)
    stopping = threading.Thread(target=session.stop)
    stopping.start()
    time.sleep(0.15)
    assert session.state == "off"  # although the files still load
    session.warm_up = lambda: None
    session.start()
    loading.set()
    stopping.join()
    assert session.running and session.state != "off"
    session.stop()
