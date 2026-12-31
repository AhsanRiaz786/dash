"""Crash reports: only after a yes, only facts about the code, and not again and again."""

import http.server
import json
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
import shiboken6
from PySide6.QtCore import Q_ARG, QMetaObject, QUrl
from PySide6.QtQml import QQmlComponent
from test_interface import app, open_dash, shown, spin  # noqa: F401

from dash_app.core import reports
from dash_app.core.settings import Settings

SECRET = "What is my salary at Miller and Sons"
SHIPPED = reports.ADDRESS     # read before a test puts another one there


@pytest.fixture
def inbox(monkeypatch):
    """A place that collects reports, on this computer."""
    got = []

    class Desk(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            got.append((self.path, dict(self.headers), self.rfile.read(int(self.headers["Content-Length"])).decode()))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *_):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Desk)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(reports, "ADDRESS", f"http://abc123@127.0.0.1:{server.server_port}/7")
    monkeypatch.setattr(reports, "_settings", None)
    yield got
    server.shutdown()


def broken(kind=ValueError):
    question = SECRET  # a local variable, as they lie around in a real crash
    try:
        raise kind(f"could not answer {question!r} from C:/Users/sam/cv.pdf")
    except kind as error:
        return error


def wait_for(got, number=1, seconds=4):
    end = time.time() + seconds
    while len(got) < number and time.time() < end:
        time.sleep(0.02)
    time.sleep(0.1)
    return len(got)


def test_the_address_that_goes_out_is_a_proper_one(monkeypatch):
    assert "sentry.io" not in reports.ADDRESS       # no test ever reaches the real place
    monkeypatch.setattr(reports, "ADDRESS", SHIPPED)
    assert reports.possible() and reports._target()[0].startswith("https://")


def test_nothing_is_sent_before_a_yes(inbox, private_home, monkeypatch):
    settings = Settings()
    monkeypatch.setattr(reports, "_settings", settings)
    reports.tell(broken())
    assert wait_for(inbox, seconds=0.4) == 0
    settings.set("help.reports", True)
    reports.tell(broken())
    assert wait_for(inbox) == 1
    settings.set("help.reports", False)
    reports.tell(broken(KeyError))
    assert wait_for(inbox, 2, 0.4) == 1


def test_a_report_holds_no_word_of_the_person(inbox, private_home, monkeypatch):
    settings = Settings()
    settings.set("help.reports", True)
    monkeypatch.setattr(reports, "_settings", settings)
    reports.tell(broken())
    assert wait_for(inbox) == 1
    path, headers, body = inbox[0]
    assert path == "/api/7/envelope/" and "sentry_key=abc123" in headers["X-Sentry-Auth"]
    for private in (SECRET, "salary", "sam", "cv.pdf", "Users", "could not answer", "question"):
        assert private not in body
    head, kind, event = map(json.loads, body.split("\n"))
    assert kind == {"type": "event"} and head["event_id"] == event["event_id"]
    # A new fact in a report has to be added here, and to what the person is shown.
    assert set(event) == {"event_id", "timestamp", "platform", "level", "release", "contexts", "exception", "sdk"}
    wrong, = event["exception"]["values"]
    assert set(wrong) == {"type", "stacktrace"} and wrong["type"] == "ValueError"
    assert all(set(step) == {"filename", "function", "lineno", "in_app"} for step in wrong["stacktrace"]["frames"])
    assert event["sdk"]["settings"] == {"infer_ip": "never"}


def test_folders_with_a_name_in_them_stay_out():
    for given, told in ((r"C:\Users\sam\AppData\Dash\_internal\dash_app\ui\shell.py", "dash_app/ui/shell.py"),
                        ("/Users/sam/env/lib/site-packages/requests/api.py", "requests/api.py"),
                        (r"C:\Users\sam\secret.py", "secret.py"), ("dash_app/core/log.py", "dash_app/core/log.py")):
        assert reports._place(given) == told


def test_the_same_crash_goes_once_a_day_and_five_are_the_most(inbox, private_home, monkeypatch):
    settings = Settings()
    settings.set("help.reports", True)
    monkeypatch.setattr(reports, "_settings", settings)
    for _ in range(3):
        reports.tell(broken())
    assert wait_for(inbox, 2, 0.5) == 1
    for number in range(9):
        reports.tell(broken(type(f"Odd{number}", (Exception,), {})))
    assert wait_for(inbox, 6, 1) == 5


def test_a_caught_crash_and_one_in_a_thread_are_both_told(inbox, private_home, monkeypatch):
    settings = Settings()
    settings.set("help.reports", True)
    monkeypatch.setattr("sys.excepthook", lambda *_: None)
    monkeypatch.setattr("threading.excepthook", lambda *_: None)
    logger = logging.getLogger("dash")
    before = list(logger.handlers)
    try:
        reports.install(settings)
        try:
            raise OSError(SECRET)
        except OSError:
            logger.exception("Something did not work")

        def work():
            raise LookupError(SECRET)
        thread = threading.Thread(target=work)
        thread.start()
        thread.join()
        assert wait_for(inbox, 2) == 2
        assert {json.loads(body.split("\n")[2])["exception"]["values"][0]["type"] for _, _, body in inbox} == {"OSError", "LookupError"}
        assert SECRET not in str(inbox)
    finally:
        logger.handlers[:] = before


@pytest.mark.parametrize("address", ["", "http://abc@example.com/1", "https://example.com/1", "https://abc@example.com/", "https://abc@example.com/x"])
def test_without_a_proper_address_dash_does_not_even_ask(address, monkeypatch, open_dash):  # noqa: F811
    monkeypatch.setattr(reports, "ADDRESS", address)
    assert not reports.possible()
    dash = open_dash({"app.welcome_step": 8})
    assert "Help out" not in shown(dash, "Welcome")[0].property("steps").toVariant()


def test_what_is_shown_is_all_that_is_sent():
    names = [one["name"] for one in reports.sample()]
    assert names == ["What broke", "Where in the code", "Dash", "System", "When", "Report number"]
    assert all(one["value"] for one in reports.sample())


def test_a_no_is_asked_about_once_and_then_respected(inbox, open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcome_step": 8})
    step = shown(dash, "HelpOut")[0]
    assert step.property("scene") == "ask" and dash.settings.get("help.reports") is False
    QMetaObject.invokeMethod(step, "no")
    assert step.property("scene") == "sure"
    QMetaObject.invokeMethod(step, "no")
    assert step.property("scene") == "cry" and dash.settings.get("help.asked") is True
    assert spin(app, lambda: step.property("scene") == "fine", 5)
    step.setProperty("scene", "ask")  # they look at it again: no second round of asking
    QMetaObject.invokeMethod(step, "no")
    assert step.property("scene") == "fine" and dash.settings.get("help.reports") is False


def test_starting_over_with_the_settings_switches_nothing_on(private_home):
    settings = Settings()
    settings.update({"help.asked": True, "help.reports": False})
    settings.reset()
    assert settings.get("help.asked") is True and settings.get("help.reports") is False


def test_the_switch_in_the_settings_goes_off_with_one_press(inbox, open_dash, app):  # noqa: F811
    dash = open_dash({"app.welcomed": True, "app.guided": True, "app.seen_edition": "smooth", "help.reports": True, "help.asked": True})
    card = QQmlComponent(dash.engine)
    card.setData(b"import QtQuick\nimport Dash\nHelpCard { width: 600 }", QUrl())
    drawn = card.create(dash.engine.rootContext())
    assert drawn is not None, card.errorString()
    QMetaObject.invokeMethod(drawn, "turn", Q_ARG("QVariant", False))
    assert dash.settings.get("help.reports") is False and drawn.property("face") == "gloomy"
    assert spin(app, lambda: drawn.property("face") == "success", 5)  # it is sad for a moment only
    shiboken6.delete(drawn)


def test_a_mistake_in_a_page_tells_its_place_and_not_its_words(inbox, private_home, monkeypatch):
    settings = Settings()
    settings.set("help.reports", True)
    monkeypatch.setattr(reports, "_settings", settings)
    reports.drawn("qrc:/sam/qml/pages/Notes.qml:12: Binding loop detected")
    reports.drawn(f"file:///C:/Users/sam/dash_app/ui/qml/pages/Notes.qml:41:9: TypeError: Cannot read '{SECRET}' of null")
    assert wait_for(inbox) == 1
    wrong = json.loads(inbox[0][2].split("\n")[2])["exception"]["values"][0]
    assert wrong["type"] == "TypeError"
    assert wrong["stacktrace"]["frames"] == [{"filename": "dash_app/ui/qml/pages/Notes.qml", "function": "page", "lineno": 41, "in_app": True}]
    assert SECRET not in str(inbox) and "sam" not in str(inbox)


FALL = """from dash_app.core import paths, reports
import faulthandler
reports.watch()
def deep(): faulthandler._sigsegv()
deep()
"""


def test_the_next_start_tells_about_a_hard_crash_once(inbox, private_home, monkeypatch):
    settings = Settings()
    settings.set("help.reports", True)
    root = str(Path(reports.__file__).resolve().parents[2])
    done = subprocess.run([sys.executable, "-c", FALL], cwd=root, capture_output=True, env={**os.environ, "PYTHONPATH": root}, timeout=30)
    assert done.returncode != 0
    monkeypatch.setattr(reports, "_settings", settings)
    reports.watch()
    try:
        assert wait_for(inbox) == 1
        wrong = json.loads(inbox[0][2].split("\n")[2])["exception"]["values"][0]
        assert wrong["type"] in ("AccessViolation", "SegmentationFault") and wrong["stacktrace"]["frames"][-1]["function"] == "deep"
    finally:
        reports.rest()
    left = private_home / "fell.txt"
    assert not left.exists()
    left.write_text("Windows fatal exception: code 0x8001010d\n", encoding="utf-8")     # Windows deals with these itself
    reports.watch()
    reports.rest()
    assert wait_for(inbox, 2, 0.4) == 1


def test_a_hard_crash_stays_here_without_a_yes(inbox, private_home, monkeypatch):
    monkeypatch.setattr(reports, "_settings", Settings())
    (private_home / "fell.txt").write_text('Fatal Python error: Aborted\n\n  File "dash_app/ui/shell.py", line 9 in main\n', encoding="utf-8")
    reports.watch()
    reports.rest()
    assert wait_for(inbox, 1, 0.4) == 0


def test_a_fault_that_dash_can_live_with_is_told_too(inbox, private_home, monkeypatch):
    from dash_app.engine import sources

    settings = Settings()
    settings.set("help.reports", True)
    monkeypatch.setattr(reports, "_settings", settings)
    monkeypatch.setattr(sources, "_look_again", lambda: (_ for _ in ()).throw(RuntimeError(SECRET)))
    assert sources.microphones() == []
    assert wait_for(inbox) == 1 and SECRET not in str(inbox)
