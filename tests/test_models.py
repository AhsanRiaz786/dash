"""Checks against the real model files. Skipped until they are downloaded.

Set DASH_TEST_MODELS to a data folder that already holds them.
"""

import os
import shutil
import threading
from pathlib import Path

import pytest

from dash_app.engine import catalog, download

HOME = os.environ.get("DASH_TEST_MODELS", "")


@pytest.fixture
def models(monkeypatch):
    if not HOME:
        pytest.skip("DASH_TEST_MODELS is not set")
    monkeypatch.setenv("DASH_HOME", HOME)


def test_questions_are_told_from_chatter(models):
    from dash_app.engine.embed import Embedder
    from dash_app.engine.question import NOISE, PERSONAL, TECHNICAL, QuestionClassifier

    classify = QuestionClassifier(Embedder()).classify
    assert classify("What is the difference between TCP and UDP?")[0] == TECHNICAL
    assert classify("How would you design a rate limiter?")[0] == TECHNICAL
    assert classify("Tell me about yourself.")[0] == PERSONAL
    assert classify("Um, okay, right.")[0] == NOISE
    assert classify("Tell me about a time you faced a difficult challenge.")[1] > 65


def test_ordinary_meeting_questions_count_and_small_talk_does_not(models):
    from dash_app.engine.embed import Embedder
    from dash_app.engine.question import NOISE, QuestionClassifier

    sorter = QuestionClassifier(Embedder())
    asked = ("What did we agree about the budget last week?", "Who is going to call the supplier tomorrow?",
             "How do we handle refunds after thirty days?", "So what exactly is included in the basic package?")
    for text in asked:
        kind, sure = sorter.classify(text)
        assert kind != NOISE and sure > 65, text
    for text in ("Can you hear me?", "How was your weekend?", "Who wants to go first?", "Let me share my screen.",
                 "We moved the release to Thursday because of the sandbox."):
        assert sorter.classify(text)[0] == NOISE, text
    sorter.meetings = False
    assert sorter.classify(asked[0])[0] == NOISE


def test_search_goes_by_meaning(models, tmp_path):
    from dash_app.engine.embed import Embedder
    from dash_app.engine.library import Library

    library = Library(Embedder(), tmp_path / "search.db")
    for name, text in (("net.txt", "Packets that go missing are sent again by TCP."),
                       ("cook.txt", "Boil the pasta for nine minutes, then drain it.")):
        (tmp_path / name).write_text(text, encoding="utf-8")
        library.add(tmp_path / name, "notes")
    assert "TCP" in library.search("How does the transport layer handle loss?", 1)[0]



@pytest.fixture
def small(tmp_path, monkeypatch):
    """A tiny model served over HTTP that supports resuming."""
    import hashlib
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    data = bytes(range(256)) * 4000

    class Handler(BaseHTTPRequestHandler):
        ranges = []

        def log_message(self, *_):
            pass

        def do_GET(self):
            start = int(self.headers.get("Range", "bytes=0-")[6:-1])
            Handler.ranges.append(start)
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(data) - start))
            self.end_headers()
            self.wfile.write(data[start:])

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("DASH_MODEL_HOST", f"http://127.0.0.1:{server.server_port}")
    item = catalog.ModelFile("model.bin", len(data), hashlib.sha256(data).hexdigest())
    yield catalog.Model("tiny", "", "", "a/b", "main", (item,)), Handler.ranges
    server.shutdown()


def test_download_resumes_and_checks(small):
    model, ranges = small
    model.folder.mkdir(parents=True)
    (model.folder / "model.bin.part").write_bytes((bytes(range(256)) * 4000)[:5000])
    seen = []
    download.download([model], lambda done, total: seen.append((done, total)), threading.Event())
    assert ranges == [5000] and model.ready and seen[-1] == (model.size, model.size)


def test_damaged_and_interrupted_downloads(small):
    model, _ = small
    model.folder.mkdir(parents=True)
    (model.folder / "model.bin.part").write_bytes(b"wrong" * 1000)
    with pytest.raises(download.DownloadError):
        download.download([model], lambda *_: None, threading.Event())
    assert not model.ready
    stop = threading.Event()
    stop.set()
    with pytest.raises(download.Cancelled):
        download.download([model], lambda *_: None, stop)
    shutil.rmtree(model.folder)


def test_a_download_that_ends_early_keeps_what_arrived(small):
    model, _ = small
    longer = catalog.ModelFile("model.bin", model.size + 500, model.files[0].sha256)
    with pytest.raises(download.DownloadError) as problem:
        download.download([catalog.Model("tiny", "", "", "a/b", "main", (longer,))],
                          lambda *_: None, threading.Event())
    assert "dropped" in problem.value.message
    assert (model.folder / "model.bin.part").stat().st_size == model.size


def test_a_damaged_file_of_the_right_size_is_removed(small):
    model = small[0] if isinstance(small, tuple) else small
    download.download([model], lambda *_: None, threading.Event())
    assert download.drop_broken([model]) == 0 and model.ready
    file = model.folder / "model.bin"
    file.write_bytes(b"\0" * file.stat().st_size)
    assert model.ready and download.drop_broken([model]) == 1 and not model.ready
