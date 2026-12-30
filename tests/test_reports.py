"""Crash reports: only after a yes, only facts about the code, and not again and again."""

import http.server
import json
import logging
import threading
import time

import pytest

from dash_app.core import reports
from dash_app.core.settings import Settings

SECRET = "What is my salary at Miller and Sons"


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


def test_what_is_shown_is_all_that_is_sent():
    names = [one["name"] for one in reports.sample()]
    assert names == ["What broke", "Where in the code", "Dash", "System", "When", "Report number"]
    assert all(one["value"] for one in reports.sample())


def test_starting_over_with_the_settings_switches_nothing_on(private_home):
    settings = Settings()
    settings.update({"help.asked": True, "help.reports": False})
    settings.reset()
    assert settings.get("help.asked") is True and settings.get("help.reports") is False
