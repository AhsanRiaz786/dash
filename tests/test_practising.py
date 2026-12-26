"""Earlier answers to a question, and going back to one."""

import csv
import time

from test_interface import app, open_dash, spin  # noqa: F401

from dash_app.engine import practice
from dash_app.engine.history import History

READY = {"app.welcomed": True, "app.guided": True, "app.seen_edition": "desktop"}
SAID = "WORKED: You led with the team.\nIMPROVE: Name the result.\nTRY: We cut the queue in half."


def test_what_was_kept_comes_back_in_its_parts():
    text = practice.record("I lead a team of six.", SAID)
    assert practice.recall(text) == {"said": "I lead a team of six.", "worked": "You led with the team.",
                                     "improve": "Name the result.", "try": "We cut the queue in half."}
    assert practice.recall(practice.record("Only said."))["said"] == "Only said."
    assert practice.readable(text) == ("You said: I lead a team of six.\n\nWhat worked: You led with the team."
                                       "\n\nWhat to change: Name the result.\n\nTry saying: We cut the queue in half.")


def test_the_last_answers_to_one_question_newest_first(private_home):
    history = History()
    for n in range(5):
        history.add("practice", "Why us?", practice.record(f"Answer {n}"), "groq", 1.0)
        time.sleep(0.002)
    history.add("typed", "Why us?", "Not practice", "groq", 1.0)
    history.add("practice", "Why now?", practice.record("Another"), "groq", 1.0)
    found = [practice.recall(one.answer)["said"] for one in history.attempts("Why us?")]
    assert found == ["Answer 4", "Answer 3", "Answer 2"]
    history.close()


def test_the_table_and_the_page_show_words_and_no_marks(open_dash, app, tmp_path):  # noqa: F811
    dash = open_dash(READY)
    dash.session.history.add("practice", "Why us?", practice.record("Because.", SAID), "groq", 1.0)
    dash.past.refresh()
    one = dash.past.items[0]
    assert one["parts"]["try"] == "We cut the queue in half." and "TRY:" not in one["answer"]
    dash.session.history.export(tmp_path / "all.csv")
    row = list(csv.reader((tmp_path / "all.csv").open(encoding="utf-8-sig")))[1]
    assert "What to change: Name the result." in row[3] and "**" not in row[3]


def test_earlier_answers_stand_under_their_question_and_go_with_it(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    number = dash.session.history.add("practice", "Why us?", practice.record("Because.", SAID), "groq", 1.0)
    assert dash.coach.ask("Why us?")
    assert spin(app, lambda: [one["said"] for one in dash.coach.earlier] == ["Because."])
    assert dash.coach.earlier[0]["when"] == "Today" and dash.coach.earlier[0]["try"]
    dash.past.remove(number)
    assert spin(app, lambda: dash.coach.earlier == [])


def test_a_question_comes_back_unless_something_is_going_on(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    known = next(iter(practice.bank().values()))[0]
    assert dash.coach.ask(known.text) and dash.coach.question["cover"] == known.listen_for
    dash.coach.start_mock(3)
    asked = dash.coach.question["text"]
    assert not dash.coach.ask("Why us?") and dash.coach.question["text"] == asked
