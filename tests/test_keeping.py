"""Nothing that a person wrote, said or chose is lost, and nothing private is kept by surprise."""

import sqlite3
import threading
import time

from PySide6.QtCore import QObject, QUrl
from PySide6.QtQml import QQmlExpression

from dash_app.core import keys, paths
from dash_app.engine.answers import Answer
from dash_app.engine.errors import AnswerError
from test_interface import app, open_dash, spin  # noqa: F401
from test_recover import READY, said


def test_the_history_shows_what_was_asked_for_at_the_moment_it_changes(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    for number in range(40):
        dash.history.add("typed" if number % 2 else "voice", f"Question {number} about Élan", "Yes.", "groq", 1.0)
    seen = []
    dash.past.refresh()
    page = QQmlExpression(dash.engine.rootContext(), dash.window, "Past.items.length")
    page.setNotifyOnValueChanged(True)
    page.evaluate()
    # The page reads the list at the moment of the signal, before any other listener hears of it.
    page.valueChanged.connect(lambda: seen.append(page.evaluate()[0]))
    dash.past.filter("question 17", "", False)
    assert seen[-1:] == [1]
    dash.past.filter("elan", "voice", False)
    assert seen[-1] == 20
    dash.past.filter(" ".join(f"word{n}" for n in range(1200)), "", False)
    assert seen[-1] == 0 and not dash.past.stuck


def test_everything_deleted_in_a_row_comes_back_together(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    ids = [dash.history.add("typed", f"Question {n}", "Yes.", "groq", 1.0) for n in range(5)]
    dash.past.refresh()
    for ident in ids:
        dash.past.remove(ident)
    assert spin(app, lambda: len(dash.past._gone) == 5) and not dash.past.items
    toasts = [one for one in dash.window.findChildren(QObject) if one.metaObject().className().startswith("Toasts")]
    QQmlExpression(dash.engine.rootContext(), toasts[0], "jobs[count]()").evaluate()
    assert spin(app, lambda: len(dash.past.items) == 5)


def test_deleting_from_a_busy_file_does_not_hold_up_the_window(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    ident = dash.history.add("typed", "Kept", "Yes.", "groq", 1.0)
    holder = sqlite3.connect(paths.database_file())
    holder.execute("BEGIN EXCLUSIVE")
    said_so = []
    dash.past.failed.connect(said_so.append)
    began = time.monotonic()
    dash.past.remove(ident)
    assert time.monotonic() - began < 0.2
    assert spin(app, lambda: said_so)
    holder.close()
    assert spin(app, lambda: [one["question"] for one in dash.past.items] == ["Kept"], 12)


def test_reset_keeps_what_may_be_kept_and_sent(open_dash, app):  # noqa: F811
    chosen = {"history.save": False, "documents.use": False, "memory.resume": False, "memory.turns": 0}
    dash = open_dash({**READY, **chosen})
    dash.settings.reset()
    assert {key: dash.settings.get(key) for key in chosen} == chosen


def test_a_typed_question_stands_in_the_history_as_it_was_typed(open_dash, app):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)

    def ask(work):
        before = dash.live.count
        work()
        assert spin(app, lambda: dash.live.count > before and dash.live.turn["status"] == "done")

    dash.settings.set("history.save", False)
    ask(lambda: dash.live.ask("What is a private matter?"))
    dash.settings.set("history.save", True)
    ask(lambda: dash.live.refine("Make it shorter"))
    ask(lambda: dash.live.ask("What is TCP?"))
    ask(lambda: dash.live.refine("Give an example"))
    titles = [entry.question for entry in dash.history.find()]
    assert titles[2:] == ["Make it shorter"] and titles[1] == "What is TCP?"
    assert titles[0].startswith("Give an example: ")


def test_a_question_that_was_not_sent_waits_in_its_box(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    dash.live.write("Half a questi")
    assert dash.live.draft == "Half a questi"


def test_a_deleted_answer_never_gives_its_number_away(private_home):
    from dash_app.engine.history import History
    history = History()
    first = history.add("typed", "One", "1", "groq", 1.0)
    gone = history.remove(first)
    second = history.add("typed", "Two", "2", "groq", 1.0)
    history.restore(gone)
    history.restore(gone)
    assert second != first and [one.question for one in history.find()] == ["Two", "One"]


def interview(dash, app, size=2):
    keys.put("groq", "mock-good-key")
    dash.coach.start_mock(size)


def test_the_answers_of_an_interview_stay_when_the_feedback_fails(open_dash, app, monkeypatch):  # noqa: F811
    dash = open_dash(READY)
    interview(dash, app)

    def refuse(*_args):
        raise AnswerError("quota", "Used up.")

    monkeypatch.setattr(dash.session.answerer, "ask", refuse)
    for said in ("I listened first.", "I changed the plan."):
        dash.coach.submit(said)
    assert spin(app, lambda: all(one["status"] == "failed" and one["kept"] for one in dash.coach.mock_answers))
    dash.coach.leave_mock()
    kept = [entry.answer for entry in dash.history.find(source="practice")]
    assert len(kept) == 2 and "I changed the plan." in kept[0] and "Feedback" not in kept[0]


def test_feedback_joins_the_answer_it_belongs_to(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    interview(dash, app)
    dash.coach.submit("I listened first.")
    dash.coach.submit("I changed the plan.")
    assert spin(app, lambda: all(one["status"] == "done" for one in dash.coach.mock_answers))
    assert spin(app, lambda: all("**Feedback**" in e.answer for e in dash.history.find()) and len(dash.history.find()) == 2)


def test_new_questions_wait_until_the_interview_is_over(open_dash, app, monkeypatch):  # noqa: F811
    dash = open_dash(READY)
    interview(dash, app)
    heard, question = said(dash), dash.coach.question["text"]
    dash.coach.draft("I would begin with")
    monkeypatch.setattr(dash.session.answerer, "ask",
                        lambda *_args: Answer("Why this job at all?\nWhat did you do last year?", "groq", 1.0))
    dash.coach.make_own("Baker")
    assert spin(app, lambda: heard and not dash.coach.making)
    assert dash.coach.question["text"] == question and dash.coach.answer == "I would begin with"
    assert len(dash.coach.own) == 2 and "ready" in heard[0]


def test_an_unsent_practice_answer_can_be_found_again(open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    question, left = dash.coach.question["text"], []
    dash.coach.left.connect(lambda: left.append(1))
    dash.coach.draft("I would start with the deadline.")
    dash.coach.next()
    assert left and dash.coach.answer == "" and dash.coach.question["text"] != question
    dash.coach.back()
    assert dash.coach.question["text"] == question and dash.coach.answer == "I would start with the deadline."


def test_a_newer_file_takes_the_place_of_the_old_one(private_home, tmp_path):
    from test_interface import WordVectors
    from dash_app.engine.library import Library
    library = Library(WordVectors())
    names = {}
    for folder, text in (("a", "Baker for four years in Leeds. Leads a team of six."),
                         ("b", "Baker for five years in Leeds. Leads a team of nine."),
                         ("c", "Ideas about gardens: roses, tulips, water and light.")):
        (tmp_path / folder).mkdir()
        file = tmp_path / folder / "cv.txt"
        file.write_text(text, encoding="utf-8")
        names[folder] = library.add(file, "resume" if folder == "a" else "")
    assert names["b"].renewed and names["b"].kind == "resume" and not names["c"].renewed
    assert {one.id for one in library.list()} == {names["b"].id, names["c"].id}
    assert len(list(paths.documents_dir().iterdir())) == 2


def test_every_refused_file_stays_named(open_dash, app, tmp_path):  # noqa: F811
    dash = open_dash(READY)
    for name in ("one.png", "two.zip"):
        (tmp_path / name).write_text("x", encoding="utf-8")
        dash.docs.add([QUrl.fromLocalFile(str(tmp_path / name))])
    dash.docs.add([QUrl("https://example.com/cv.pdf")])
    assert dash.docs.problem["title"] == "3 files were not added"
    assert all(name in dash.docs.problem["fix"] for name in ("one.png", "two.zip", "example.com: This is a link"))
    dash.docs.dismiss()
    assert dash.docs.problem is None


def test_a_damaged_model_file_does_not_stop_an_answer(open_dash, app, monkeypatch):  # noqa: F811
    keys.put("groq", "mock-good-key")
    dash = open_dash(READY)

    def broken(*_args):
        raise RuntimeError("model.onnx is damaged")

    monkeypatch.setattr(dash.library, "find", broken)
    monkeypatch.setattr(dash.library, "list", lambda: ["cv.pdf"])
    monkeypatch.setattr(dash.session, "_sorter", broken)
    dash.live.ask("Tell me about yourself")
    assert spin(app, lambda: dash.live.turn and dash.live.turn["status"] == "done")
    assert dash.live.turn["unread"] and not dash.live.turn["stranger"]


def test_the_newest_key_wins_over_a_slow_older_check(open_dash, app, monkeypatch):  # noqa: F811
    from dash_app.engine import providers
    dash, slow = open_dash(READY), threading.Event()

    def models(_provider, _address, key):
        if key == "first":
            slow.wait(5)
        return ["a-model"]

    monkeypatch.setattr(providers, "models", models)
    dash.keys.check("groq", "first")
    dash.keys.check("groq", "second")
    assert spin(app, lambda: keys.get("groq") == "second")
    slow.set()
    spin(app, lambda: False, 0.4)
    assert keys.get("groq") == "second"
