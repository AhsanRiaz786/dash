"""Earlier answers to a question, and going back to one."""

import csv
import time

from test_interface import app, open_dash, spin  # noqa: F401

from dash_app.engine import practice
from dash_app.engine.history import History

READY = {"app.welcomed": True, "app.guided": True, "app.seen_edition": "smooth"}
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


SAY = "I lead a team of six and I moved our orders online last spring."


def pressed(dash, name: str) -> None:
    """Press the button with these words, as a person would."""
    from test_interface import shown

    from PySide6.QtCore import QMetaObject

    found = [one for one in shown(dash, "Push") if one.property("text") == name and one.isVisible()]
    assert found, name
    QMetaObject.invokeMethod(found[0], "press")


def write(dash, words: str) -> None:
    from test_interface import shown

    next(one for one in shown(dash, "Area") if one.property("name") == "Your answer").setProperty("text", words)
    dash.coach.draft(words)


def typing(dash, where: str = "Your answer") -> bool:
    """The keyboard is in the field with this name."""
    now = dash.window.activeFocusItem()
    while now is not None and now.property("name") != where:
        now = now.parentItem()
    return now is not None


def texts(item) -> list:
    """Every piece of text below an item that can be seen, rows of a list included."""
    found = [item] if item.metaObject().className().startswith("Txt") else []
    return found + [one for child in item.childItems() if child.isVisible() for one in texts(child)]


def at_practice(open_dash, app):  # noqa: F811
    from dash_app.core import keys

    keys.put("groq", "mock-good-key")
    dash = open_dash({**READY, "app.reduce_motion": True})
    dash.window.setProperty("page", "practice")
    dash.window.show()
    spin(app, lambda: False, 0.4)
    return dash


def test_every_question_of_a_second_interview_begins_empty(open_dash, app):  # noqa: F811
    from test_interface import shown

    from PySide6.QtCore import QMetaObject

    dash = at_practice(open_dash, app)
    page = shown(dash, "Practice")[0]
    for _round in range(2):
        dash.coach.start_mock(3)
        for number in range(3):
            assert dash.coach.answer == "", number
            write(dash, SAY)
            QMetaObject.invokeMethod(page, "hand_in")
            QMetaObject.invokeMethod(page, "hand_in")  # a second press in the same moment hands nothing in
            assert len(dash.coach.mock_answers) == number + 1
            spin(app, lambda: False, 0.05)
        assert spin(app, lambda: dash.coach.phase == "summary")
        dash.coach.leave_mock()


def test_the_keyboard_is_where_the_next_thing_happens(open_dash, app):  # noqa: F811
    dash = at_practice(open_dash, app)
    pressed(dash, "Another question")
    assert spin(app, lambda: typing(dash))
    write(dash, SAY)
    pressed(dash, "Check my answer")
    assert spin(app, lambda: dash.coach.phase == "feedback")
    assert spin(app, lambda: dash.window.activeFocusItem() and dash.window.activeFocusItem().property("text") == "Next question")
    pressed(dash, "Next question")
    assert spin(app, lambda: typing(dash)) and dash.coach.answer == ""


def test_words_that_come_back_can_be_carried_on(open_dash, app):  # noqa: F811
    dash = at_practice(open_dash, app)
    assert spin(app, lambda: typing(dash))  # the page is ready for the first word
    write(dash, "I led the")
    pressed(dash, "Another question")
    dash.coach.back()
    assert spin(app, lambda: typing(dash) and dash.window.activeFocusItem().property("text") == "I led the")
    assert dash.window.activeFocusItem().property("cursorPosition") == len("I led the")
    dash.live.write("Why do we")
    dash.window.setProperty("page", "session")
    assert spin(app, lambda: dash.window.activeFocusItem() and dash.window.activeFocusItem().property("text") == "Why do we")
    assert dash.window.activeFocusItem().property("cursorPosition") == len("Why do we")


def test_an_interview_asks_as_if_for_the_first_time(open_dash, app):  # noqa: F811
    dash = at_practice(open_dash, app)
    begun = {}
    for number in range(40):  # an answer begun for every question of a small topic
        dash.coach.pick("System design")
        begun.setdefault(dash.coach.question["text"], f"Begun {number}")
        dash.coach.draft(begun[dash.coach.question["text"]])
    dash.coach.start_mock(5)
    for _ in range(5):
        assert dash.coach.answer == ""
        dash.coach.skip()
    dash.coach.leave_mock()
    kept = next(one for one in begun if dash.coach.ask(one))
    assert dash.coach.question["text"] == kept and dash.coach.answer == begun[kept]


def test_a_job_description_leads_back_to_the_interview(open_dash, app):  # noqa: F811
    from test_interface import shown

    dash = at_practice(open_dash, app)
    page = shown(dash, "Practice")[0]
    pressed(dash, "Mock interview")
    spin(app, lambda: False, 0.2)
    pressed(dash, "Use a job description")
    assert spin(app, lambda: typing(dash, "Job description or questions"))
    dash.window.activeFocusItem().setProperty("text", "Shop manager for a team of six")
    spin(app, lambda: False, 0.2)
    pressed(dash, "Write questions from this")
    assert spin(app, lambda: dash.coach.topic == "Yours" and page.property("asking"))
    assert spin(app, lambda: dash.window.activeFocusItem().property("text") == "Begin")


def test_every_page_begins_at_the_same_left_edge(open_dash, app):  # noqa: F811
    from PySide6.QtCore import QPointF

    dash = at_practice(open_dash, app)
    for width in (780, 1060, 1440):
        dash.window.resize(width, 740)
        spin(app, lambda: False, 0.6)                 # the menu has folded or opened
        edges = set()
        for page, title in (("meetings", "Meetings"), ("practice", "Practice"), ("history", "History"), ("documents", "Documents"), ("profile", "Profile"), ("settings", "Settings")):
            dash.window.setProperty("page", page)
            spin(app, lambda: False, 0.3)
            edges |= {round(one.mapToScene(QPointF(0, 0)).x()) for one in texts(dash.window.contentItem())
                      if one.property("text") == title and one.property("font").pixelSize() == 30}
        assert len(edges) == 1, (width, edges)


def test_no_message_covers_the_way_on(open_dash, app):  # noqa: F811
    from test_interface import shown

    from PySide6.QtCore import QPointF, QRectF

    dash = at_practice(open_dash, app)
    dash.window.resize(1060, 580)
    spin(app, lambda: False, 0.3)
    write(dash, SAY)
    pressed(dash, "Another question")  # says that the answer is kept
    spin(app, lambda: False, 0.4)

    def place(item) -> QRectF:
        return QRectF(item.mapToScene(QPointF(0, 0)), item.mapToScene(QPointF(item.width(), item.height())))

    message = [one for one in texts(dash.window.contentItem()) if one.property("text") == "Your answer is kept with its question"]
    ways = [one for one in shown(dash, "Push") if one.property("text") in ("Record", "Another question") and one.isVisible()]
    assert message and len(ways) == 2
    assert not any(place(message[0]).intersects(place(one)) for one in ways)


def test_the_history_is_as_it_was_left(open_dash, app):  # noqa: F811
    from test_interface import shown

    dash = at_practice(open_dash, app)
    long = "How would you explain to a new colleague " + "why the orders are packed in this order and not in another one " * 3 + "?"
    number = dash.session.history.add("typed", long, "Because of the van.", "groq", 1.0)
    dash.session.history.add("voice", "What is a van?", "A car.", "groq", 1.0)
    dash.window.setProperty("page", "history")
    page = lambda: shown(dash, "History")[0]  # noqa: E731
    assert spin(app, lambda: shown(dash, "History") and len(dash.past.items) == 2)
    line = lambda: next(one for one in texts(page()) if one.property("text") == long)  # noqa: E731
    assert line().property("truncated")
    page().setProperty("source", "typed")
    page().setProperty("open", number)
    spin(app, lambda: False, 0.5)
    assert not line().property("truncated") and line().property("lineCount") > 1  # all of it can be read
    dash.window.setProperty("page", "practice")
    spin(app, lambda: False, 0.5)
    dash.window.setProperty("page", "history")
    assert spin(app, lambda: shown(dash, "History") and page().property("open") == number)
    assert page().property("source") == "typed" and len(dash.past.items) == 1


def test_a_follow_up_can_be_written_before_the_answer_is_finished(open_dash, app):  # noqa: F811
    dash = at_practice(open_dash, app)
    dash.live.ask("What is a hash table?")
    assert spin(app, lambda: (dash.live.turn or {}).get("status") in ("thinking", "writing"))
    dash.live.ask_next("And a tree?")
    assert dash.live.queued == "And a tree?"
    assert spin(app, lambda: (dash.live.turn or {}).get("question") == "And a tree?")
    assert dash.live.queued == ""
    assert spin(app, lambda: (dash.live.turn or {}).get("status") == "done")
    assert [one.question for one in dash.session.history.find()] == ["And a tree?", "What is a hash table?"]


def test_only_a_fault_of_dash_can_be_reported(open_dash, app, tmp_path):  # noqa: F811
    from PySide6.QtCore import QUrl

    dash = at_practice(open_dash, app)
    dash.window.setProperty("page", "documents")
    spin(app, lambda: False, 0.3)
    (tmp_path / "song.mp3").write_bytes(b"la")
    dash.docs.add([QUrl.fromLocalFile(str(tmp_path / "song.mp3"))])
    spin(app, lambda: False, 0.2)
    seen = [one.property("text") for one in texts(dash.window.contentItem())]
    assert any("song.mp3" in one for one in seen) and "Report this problem" not in seen
