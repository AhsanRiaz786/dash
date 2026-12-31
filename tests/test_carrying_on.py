"""A download that was agreed to carries on by itself. One that was not agreed to never begins."""

import hashlib
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_interface import app, open_dash, spin  # noqa: F401

from dash_app.engine import catalog

READY = {"app.welcomed": True, "app.guided": True, "app.seen_edition": "meetings"}
DATA = bytes(range(256)) * 8000


@pytest.fixture
def line(monkeypatch, open_dash):  # noqa: F811
    """A slow line that hands out one small speech file, and notes where each request begins."""
    asked = []

    class Handler(BaseHTTPRequestHandler):
        pace = 0.02

        def log_message(self, *_):
            pass

        def do_GET(self):
            start = int(self.headers.get("Range", "bytes=0-")[6:-1])
            asked.append(start)
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(DATA) - start))
            self.end_headers()
            try:
                for at in range(start, len(DATA), 65536):
                    self.wfile.write(DATA[at:at + 65536])
                    time.sleep(Handler.pace)
            except OSError:
                pass  # Dash hung up

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    file = catalog.ModelFile("model.bin", len(DATA), hashlib.sha256(DATA).hexdigest())
    model = catalog.Model("base.en", "", "", "a/b", "main", (file,))
    monkeypatch.setenv("DASH_MODEL_HOST", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(catalog, "needed", lambda _name: (model,))
    yield model, asked, Handler
    server.shutdown()


def halfway(dash, app):  # noqa: F811
    dash.models.start()
    assert spin(app, lambda: 0 < dash.models.progress < 1), dash.models.progress


def test_nothing_is_fetched_that_nobody_asked_for(line, open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    assert not dash.models.carry_on()
    spin(app, lambda: False, 0.3)
    assert line[1] == [] and not dash.models.busy and not dash.models.paused


def test_a_download_that_was_cut_off_carries_on_where_it_stopped(line, open_dash, app):  # noqa: F811
    model, asked, handler = line
    dash = open_dash(READY)
    halfway(dash, app)
    dash.models.stop()  # Dash closes
    assert spin(app, lambda: (model.folder / "model.bin.part").exists() and not dash.models._line.locked())
    here = (model.folder / "model.bin.part").stat().st_size
    assert dash.settings.get("audio.download") == dash.settings.get("audio.model")
    handler.pace = 0
    again = open_dash(READY)  # nobody presses anything
    assert spin(app, lambda: again.models.ready)
    assert asked[-1] == here > 0
    assert spin(app, lambda: again.settings.get("audio.download") == "")  # done, so nothing begins the next time


def test_a_paused_download_waits_for_the_person(line, open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    halfway(dash, app)
    dash.models.pause()
    assert dash.models.paused and not dash.models.busy
    again = open_dash(READY)
    assert not again.models.carry_on() and again.models.paused
    assert " of " in again.models.detail
    again.models.start()  # Carry on
    assert spin(app, lambda: again.models.ready)


def test_a_cancelled_download_leaves_nothing_and_stays_cancelled(line, open_dash, app):  # noqa: F811
    model = line[0]
    dash = open_dash(READY)
    halfway(dash, app)
    dash.models.cancel()
    assert not dash.models.busy and not dash.models.paused
    assert spin(app, lambda: not list(model.folder.glob("*.part")) and not dash.models._line.locked())
    assert not open_dash(READY).models.carry_on()


def test_a_download_from_before_the_model_was_changed_is_not_taken_for_the_new_one(line, open_dash, app):  # noqa: F811
    dash = open_dash(READY)
    dash.settings.update({"audio.model": "base.en", "audio.download": "tiny.en"})
    assert not dash.models.paused and not dash.models.carry_on()
