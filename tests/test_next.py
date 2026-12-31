"""What the start page offers, and what Dash remembers for it."""

import json
import time

import pytest

from dash_app.engine import guess
from dash_app.engine.guess import DAY, HOUR, Facts, Habits, ideas

# A Wednesday, ten in the morning where the test runs.
NOW = time.mktime((2026, 6, 17, 10, 0, 0, 0, 0, -1))


def kinds(facts, habits=None, away=None, most=3):
    return [one.id for one in ideas(facts, habits or Habits(), away or {}, most)]


def test_somebody_new_is_offered_the_first_steps():
    assert kinds(Facts(NOW, can_listen=False, files="239 MB"))[0] == "files"
    assert kinds(Facts(NOW, can_listen=False, cloud_speech=True))[0] == "speech"
    assert "about" in kinds(Facts(NOW)) and "notes" in kinds(Facts(NOW))
    assert len(kinds(Facts(NOW))) == 3


def test_a_promise_comes_before_a_look_back():
    facts = Facts(NOW, tasks=[(4, 1, "Send the offer to Mia", NOW - HOUR)], meeting=(4, "Weekly", NOW - HOUR), chat=(9, "What is a hash table?", NOW - HOUR), goal="Product manager")
    found = ideas(facts, Habits(), {})
    assert [one.id for one in found] == ["task.4.1", "chat.9", "practice"]
    assert found[0].where == "meetings.4" and found[0].note == "To do"
    assert found[2].title == "Practise: Product manager"


def test_old_things_are_not_offered():
    facts = Facts(NOW, tasks=[(1, 0, "Old", NOW - 40 * DAY)], meeting=(1, "Old", NOW - 9 * DAY), chat=(1, "Old", NOW - 3 * DAY))
    assert not {"task.1.0", "meeting.1", "chat.1"} & set(kinds(facts, most=20))


@pytest.mark.parametrize("use, first", [("interviews", "practice"), ("speaking", "practice"), ("meetings", "notes"), ("classes", "notes"), ("questions", "region")])
def test_what_somebody_wants_help_with_counts(use, first):
    assert kinds(Facts(NOW, about="x", documents=1, uses=(use,)))[0] == first


def test_it_learns_the_hour():
    habits = Habits()
    for days in (1, 2, 3, 6):
        assert habits.add("practice", NOW - days * DAY)
    known = Facts(NOW, about="x", documents=2)
    assert kinds(known, habits)[0] == "practice"
    assert ideas(known, habits, {})[0].note == "Usual for now"
    evening = Facts(NOW + 11 * HOUR, about="x", documents=2)
    assert habits.pull("practice", evening.now) < habits.pull("practice", NOW) / 2
    assert not habits.usual("practice", evening.now)


def test_midnight_is_close_to_both_sides():
    late = time.mktime((2026, 6, 17, 23, 50, 0, 0, 0, -1))
    assert Habits._apart(late, late + 20 * 60) < 0.5


def test_what_is_sent_away_stays_away():
    facts = Facts(NOW, can_listen=False, files="239 MB")
    assert "files" not in kinds(facts, away={"files": NOW + 60}, most=20)
    assert kinds(facts, away={"files": NOW - 60})[0] == "files"


def test_only_kind_and_time_are_kept():
    habits = Habits()
    assert habits.add("notes", NOW) and not habits.add("notes", NOW + 60) and not habits.add("settings", NOW)
    assert json.loads(habits.text()) == [["notes", NOW]]
    for n in range(200):
        habits.add("notes", NOW + n * HOUR)
    assert len(json.loads(habits.text())) == guess.MOST


@pytest.mark.parametrize("text", ["", "nonsense", "{}", "[1]", '[["notes"]]', '[["notes", "x"]]', "null"])
def test_a_damaged_memory_starts_again(text):
    assert Habits(text).pull("notes", NOW) == 0


@pytest.mark.parametrize("hour, words", [(4, "Good evening"), (5, "Good morning"), (12, "Good afternoon"), (18, "Good evening"), (0, "Good evening")])
def test_the_greeting_fits_the_hour(hour, words):
    at = time.mktime((2026, 6, 17, hour, 5, 0, 0, 0, -1))
    assert guess.greeting("Samira, Sam", at) == f"{words}, Samira"
    assert guess.greeting(" ", at) == words


def test_long_words_are_cut_between_two():
    assert guess.short("Interview for regional manager at a large shop", 30) == "Interview for regional…"
    assert guess.short("\n\nfirst\nsecond") == "first" and guess.short("") == ""


def test_the_app_side(tmp_path, monkeypatch):
    """The bridge: learning can be switched off, and then nothing is left."""
    from types import SimpleNamespace

    from PySide6.QtCore import QObject, Signal
    from PySide6.QtWidgets import QApplication

    from dash_app.core.settings import Settings
    from dash_app.ui.bridge.next import Next
    QApplication.instance() or QApplication([])

    class Teller(QObject):
        changed = Signal()
        finished = Signal()
        pressed = Signal(str)

    class Told(QObject):
        changed = Signal(str)

    def part(**more):
        one = Teller()
        for name, value in more.items():
            setattr(one, name, value)
        return one

    settings = Settings(tmp_path / "settings.json")
    prefs = Told()
    settings.on_change(lambda key, _value: prefs.changed.emit(key))
    shell = SimpleNamespace(settings=settings, prefs=prefs, models=part(ready=True, detail=""), notes=part(), past=part(), docs=part(items=[]),
                            desk=part(failed=[], pretty=lambda chord: chord), keys=part(stt_cloud=False, stt_ready=True),
                            meetings=SimpleNamespace(list=lambda: []), history=SimpleNamespace(chats=lambda limit: []))
    bridge = Next(shell)
    bridge.did("practice")
    shell.desk.pressed.emit("region")
    shell.desk.pressed.emit("hide")
    assert [kind for kind, _at in json.loads(settings.get("app.habits"))] == ["practice", "region"]
    first = bridge.property("ideas")[0]["id"]
    bridge.send_away(first)
    assert first not in [one["id"] for one in bridge.property("ideas")]
    settings.set("app.suggest", False)
    assert settings.get("app.habits") == ""
    bridge.did("practice")
    assert settings.get("app.habits") == ""
