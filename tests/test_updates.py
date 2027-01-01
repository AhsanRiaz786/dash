"""New versions: only signed ones, nobody locked out, and nothing half installed."""

import base64
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from nacl.signing import SigningKey

import dash_app
from dash_app.core import updates
from dash_app.system import updating

SIGNER = SigningKey.generate()
FILE = os.urandom(900_000)


def signed(told, signer=SIGNER):
    body = json.dumps(told).encode()
    return json.dumps({"body": base64.b64encode(body).decode(),
                       "signature": base64.b64encode(signer.sign(body).signature).decode()}).encode()


def notice(**changes):
    file = {"url": "", "bytes": len(FILE), "sha256": hashlib.sha256(FILE).hexdigest()}
    return {"version": "9.0.0", "oldest": "0.0.0", "kind": "soft", "title": "", "text": "Faster notes.",
            "files": {updates.system() or "windows": file}, **changes}


@pytest.fixture
def site(monkeypatch):
    """A website with one notice and one file. Change `site.pages` to change what it says."""
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append((self.path, dict(self.headers)))
            data = pages.get(self.path)
            if data is None:
                return self.send_error(404)
            start = int((self.headers.get("Range") or "bytes=0-")[6:-1])
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(data) - start))
            self.end_headers()
            self.wfile.write(data[start:])

        def log_message(self, *_):
            pass

    asked, pages = [], {}
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    address = f"http://127.0.0.1:{server.server_port}"
    monkeypatch.setenv("DASH_UPDATE_HOST", address)
    monkeypatch.setattr(updates, "KEY", base64.b64encode(bytes(SIGNER.verify_key)).decode())
    monkeypatch.setattr(updates, "system", lambda: "windows")

    def tell(**changes):
        told = notice(**changes)
        told["files"] = {"windows": {**next(iter(told["files"].values())), "url": f"{address}/Dash-setup.exe"}}
        pages["/update.json"] = signed(told)

    server.pages, server.asked, server.tell = pages, asked, tell
    pages["/Dash-setup.exe"] = FILE
    tell()
    yield server
    server.shutdown()


def test_dash_run_from_its_code_asks_nobody(monkeypatch):
    monkeypatch.delenv("DASH_UPDATE_HOST", raising=False)
    assert updates.host() == "" and not updating.possible()


def test_linux_updates_identify_architecture_and_link_to_downloads(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(updates.platform, "machine", lambda: "x86_64")
    assert updates.system() == "linux-x86_64"
    monkeypatch.setattr(updates.platform, "machine", lambda: "aarch64")
    assert updates.system() == "linux-arm64"
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert updating.possible() is False


def test_only_the_maker_can_announce_a_version(site):
    assert updates.look().version == "9.0.0"
    good = json.loads(site.pages["/update.json"])
    body = json.loads(base64.b64decode(good["body"]))
    body["version"] = "9.9.9"
    for bad in (signed(notice(), SigningKey.generate()), b"", b"[]", b"{}", b"<html>", json.dumps({**good, "body": "e30="}).encode(),
                json.dumps({**good, "body": base64.b64encode(json.dumps(body).encode()).decode()}).encode()):
        site.pages["/update.json"] = bad
        with pytest.raises(updates.Wrong):
            updates.look()


def test_the_real_key_is_in_the_app():
    assert len(base64.b64decode(updates.KEY)) == 32


def test_an_older_or_equal_version_is_no_news(site):
    for version in ("0.9", "0.9.9", dash_app.__version__):
        site.tell(version=version)
        assert updates.look() is None
    major, minor, small = dash_app.__version__.split(".")
    site.tell(version=f"{major}.{int(minor) + 10}.0")  # numbers, not letters
    assert updates.look()


def test_soft_quiet_and_required(site):
    one = updates.look()
    assert (one.must, one.quiet, one.title, one.text) == (False, False, "Dash 9.0.0 is ready", "Faster notes.")
    site.tell(kind="quiet")
    assert updates.look().quiet
    site.tell(oldest="9.0.0", title="Please update")
    assert updates.look().must and updates.look().title == "Please update"
    site.tell(oldest=dash_app.__version__)
    assert not updates.look().must


def test_nothing_about_the_person_is_sent(site):
    updates.look()
    path, headers = site.asked[-1]
    assert path == "/update.json" and headers["User-Agent"] == "Dash"
    assert not {"Cookie", "Authorization", "Referer"} & set(headers)


def test_the_file_arrives_whole_or_not_at_all(site):
    told, steps = updates.look(), []
    file = updates.fetch(told, threading.Event(), steps.append)
    assert file.read_bytes() == FILE and steps[-1] == 1
    before = len(site.asked)
    assert updates.fetch(told, threading.Event(), steps.append) == file and len(site.asked) == before  # it is here already
    file.unlink()
    site.pages["/Dash-setup.exe"] = FILE[:-1] + bytes([FILE[-1] ^ 1])
    with pytest.raises(updates.Wrong):
        updates.fetch(told, threading.Event(), steps.append)
    assert not [one for one in updates.folder().iterdir() if one.name.startswith("Dash")]
    site.pages["/Dash-setup.exe"] = FILE + b"more"
    with pytest.raises((updates.Wrong, OSError)):
        updates.fetch(told, threading.Event(), steps.append)


def test_a_broken_download_carries_on(site):
    told = updates.look()
    (updates.folder() / "Dash-9.0.0.exe.part").write_bytes(FILE[:400_000])
    assert updates.fetch(told, threading.Event(), lambda _part: None).read_bytes() == FILE
    assert site.asked[-1][1]["Range"] == "bytes=400000-"


@pytest.fixture
def bridge(site, monkeypatch):
    from PySide6.QtWidgets import QApplication

    from dash_app.core.settings import Settings
    from dash_app.ui.bridge.updates import Updates

    app = QApplication.instance() or QApplication([])
    installed = []
    monkeypatch.setattr(updating, "possible", lambda: True)
    monkeypatch.setattr(updating, "install", lambda file, again: installed.append((file.name, again)))
    values = Settings()

    def make(auto=True):
        values.set("app.updates", auto)
        one = Updates(values)
        one.installed, one.left = installed, []
        one.leave.connect(lambda: one.left.append(True))
        return one

    def until(test):
        end = time.monotonic() + 8
        while not test() and time.monotonic() < end:
            app.processEvents()
            time.sleep(0.01)
        assert test()

    make.until = until
    return make


def test_it_comes_by_itself_and_goes_in_at_the_end(bridge):
    one = bridge()
    one.look()
    assert not one.card
    bridge.until(lambda: one.state == "ready")
    assert one.card and not one.left  # Dash is never closed for it
    one.not_now()
    assert not one.card
    one.finish()
    assert one.installed == [("Dash-9.0.0.exe", False)]


def test_update_now_brings_dash_back(bridge):
    one = bridge(auto=False)
    one.look()
    bridge.until(lambda: one.state == "offered")
    assert one.card
    one.finish()
    assert not one.installed  # switched off means off
    one.go()
    bridge.until(lambda: one.left)
    one.finish()
    assert one.installed == [("Dash-9.0.0.exe", True)]


def test_a_quiet_one_shows_no_card(bridge, site):
    site.tell(kind="quiet")
    one = bridge()
    one.look()
    bridge.until(lambda: one.state == "ready")
    assert not one.card and not one.must


def test_required_only_when_the_website_says_so_now(bridge, site):
    site.tell(oldest="9.0.0")
    one = bridge()
    one.look()
    bridge.until(lambda: one.must)
    site.pages.clear()  # offline from here on
    two = bridge()
    two.ask()
    bridge.until(lambda: two.state == "idle")
    assert not two.must and not two.card


def test_a_mac_that_closes_dash_still_gets_the_new_one(bridge, monkeypatch):
    one = bridge()
    one.look()
    bridge.until(lambda: one.state == "ready")
    one.go()
    monkeypatch.setattr(sys, "platform", "darwin")
    one.signing_out()  # a Mac says so at every end, not only when it turns off
    one.finish()
    assert one.installed == [("Dash-9.0.0.exe", True)]


def test_one_clear_no_leads_to_the_download(bridge, monkeypatch):
    opened = []
    monkeypatch.setattr("dash_app.ui.bridge.updates.QDesktopServices.openUrl", lambda url: opened.append(url.toString()))
    updates.tried("9.0.0")
    assert updates.tries("9.0.0") == 1
    (updates.folder() / "stuck").touch()
    one = bridge()
    one.look()
    bridge.until(lambda: one.state == "offered")
    assert one.card and not one.able
    one.go()
    assert opened == [updates.PAGE] and not one.busy and not one.left
    assert updates.tries("9.1.0") == 0  # the next version gets its own chance
    updates.tried("9.1.0")
    assert updates.tries("9.1.0") == 1


def test_no_installer_starts_while_the_computer_turns_off(bridge, monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    one = bridge()
    one.look()
    bridge.until(lambda: one.state == "ready")
    one.signing_out()
    one.finish()
    assert not one.installed


def test_a_file_that_was_exchanged_is_not_opened(bridge):
    one = bridge()
    one.look()
    bridge.until(lambda: one.state == "ready")
    (updates.folder() / "Dash-9.0.0.exe").write_bytes(b"something else")
    one.finish()
    assert not one.installed


def test_it_stops_after_two_tries_that_changed_nothing(bridge):
    for _ in range(2):
        one = bridge()
        one.look()
        bridge.until(lambda: one.state == "ready")
        one.finish()
    last = bridge()
    last.look()
    bridge.until(lambda: last.state == "offered")
    assert not last.able and last.card
    last.finish()
    assert len(last.installed) == 2


@pytest.mark.skipif(sys.platform != "darwin", reason="how a Mac app is replaced")
def test_a_mac_app_is_replaced_out_of_its_disk_image(tmp_path):
    def app(place, version):
        inside = place / "Dash.app/Contents/MacOS"
        inside.mkdir(parents=True)
        (inside / "Dash").write_text(f"#!/bin/sh\necho {version}\n")
        (inside / "Dash").chmod(0o755)
        (inside.parent / "Info.plist").write_text(
            '<?xml version="1.0"?><plist version="1.0"><dict><key>CFBundleExecutable</key><string>Dash</string>'
            '<key>CFBundleIdentifier</key><string>dash.test</string><key>CFBundlePackageType</key><string>APPL</string>'
            f'<key>CFBundleShortVersionString</key><string>{version}</string></dict></plist>')
        subprocess.run(["codesign", "--force", "--sign", "-", str(place / "Dash.app")], check=True)
        return place / "Dash.app"

    old = app(tmp_path / "Applications", "1.0.0")
    app(tmp_path / "stage", "9.0.0")
    image = tmp_path / "Dash-9.0.0.dmg"
    subprocess.run(["hdiutil", "create", "-volname", "Dash", "-srcfolder", str(tmp_path / "stage"), str(image)], check=True)
    with pytest.raises(ValueError):
        updating.unpack(image, "8.0.0")
    new = updating.unpack(image, "9.0.0")
    running = subprocess.Popen(["sleep", "1"])
    threading.Thread(target=running.wait, daemon=True).start()
    helper = updating.swap(new, old, again=False, pid=running.pid)
    assert "1.0.0" in (old / "Contents/MacOS/Dash").read_text()  # not while Dash is open
    assert helper.wait(20) == 0
    assert "9.0.0" in (old / "Contents/MacOS/Dash").read_text() and not new.exists()
    subprocess.run(["codesign", "--verify", "--strict", str(old)], check=True)
    assert not (tmp_path / "stuck").exists()

    # The Mac does not let go of the old one: it stays, and Dash hears about it.
    new = updating.unpack(image, "9.0.0")
    (new / "Contents/new").touch()
    old.parent.chmod(0o555)
    try:
        assert updating.swap(new, old, again=False, pid=running.pid).wait(20) == 0
    finally:
        old.parent.chmod(0o755)
    assert old.exists() and not (old / "Contents/new").exists() and (tmp_path / "stuck").exists()
