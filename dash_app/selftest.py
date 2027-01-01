"""Checks a built copy of Dash without touching the person's data.

    Dash --self-test report.json

Opens the real interface on an empty data folder, tries every part that packaging could
have lost, writes what it found and leaves. The exit code is 0 when all of it works.
"""

from __future__ import annotations

import json
import logging
import os
import platform
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Callable, Dict


def _imports() -> str:
    from dash_app.engine import transcribe
    from dash_app.engine.sources import sound_library

    transcribe._without_media_library()
    import faster_whisper
    import numpy
    import onnxruntime
    import pypdf
    import tokenizers
    import websockets

    parts = (onnxruntime, tokenizers, faster_whisper, numpy, pypdf, websockets, sound_library())
    return ", ".join(f"{part.__name__} {getattr(part, '__version__', '')}" for part in parts)


def _system_sound() -> str:
    if sys.platform == "darwin":
        from dash_app.system.mac_sound import capture_available
        assert capture_available()
        import CoreMedia  # noqa: F401  (every block of sound goes through it)
        return "ScreenCaptureKit"
    if sys.platform.startswith("linux"):
        from dash_app.system.linux_sound import capture_available
        assert capture_available()
        return "PulseAudio / PipeWire monitor"
    import pyaudiowpatch
    return f"WASAPI loopback, PortAudio {pyaudiowpatch.get_portaudio_version()}"


def _key_store() -> str:
    from dash_app.core import keys

    keys.put("groq", "self-test")
    try:
        assert keys.get("groq") == "self-test"
    finally:
        keys.remove("groq")
    assert keys.get("groq") == ""
    return "saved, read and removed"


def _search() -> str:
    from dash_app.engine.question import QuestionClassifier  # noqa: F401
    from dash_app.engine.history import History

    history = History()
    history.add("typed", "Does it work?", "Yes.", "test", 0.1)
    found = len(history.find("work"))
    history.close()
    assert found == 1
    return "one answer saved and found"


def _signatures() -> str:
    from dash_app.core import updates

    try:
        updates.read(b'{"body": "e30=", "signature": "' + b"A" * 86 + b'=="}')
    except updates.Wrong as error:
        assert "BadSignature" in str(error), error  # the check itself ran, and said no
        return "a wrong one is turned away"
    raise AssertionError("a wrong signature was accepted")


def _run_checks(checks: Dict[str, Callable[[], str]]) -> Dict[str, dict]:
    results = {}
    for name, check in checks.items():
        try:
            results[name] = {"works": True, "detail": str(check())}
        except Exception as error:
            results[name] = {"works": False, "detail": f"{type(error).__name__}: {error}"}
    return results


def main() -> int:
    at = sys.argv.index("--self-test") + 1
    report = Path(sys.argv[at]) if len(sys.argv) > at else Path("dash-self-test.json")
    home = tempfile.mkdtemp(prefix="dash-self-test-")
    try:
        return _look(report, home)
    finally:
        logging.shutdown()  # lets go of the log file
        shutil.rmtree(home, ignore_errors=True)


def _look(report: Path, home: str) -> int:
    os.environ["DASH_HOME"] = home
    os.environ["DASH_KEY_SERVICE"] = "Dash self test"
    os.environ["DASH_MODEL_HOST"] = os.environ["DASH_UPDATE_HOST"] = "http://127.0.0.1:9"  # downloads nothing

    from PySide6.QtCore import qInstallMessageHandler
    from dash_app.core import keys
    from dash_app.system import desktop
    from dash_app.ui.shell import Shell, make_app

    complaints = []
    qInstallMessageHandler(lambda _kind, _where, text: complaints.append(text))
    keys.use_native_store()
    app = make_app()

    def wait(seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            app.processEvents()
            time.sleep(0.005)

    def interface() -> str:
        shell = Shell(app)
        try:
            frames = []
            shell.window.frameSwapped.connect(lambda: frames.append(1))
            wait(1.5)
            shell.settings.set("app.welcomed", True)
            shell.settings.set("app.seen_edition", "smooth")
            for page in ("session", "ask", "meetings", "practice", "history", "documents", "profile", "settings"):
                shell.window.setProperty("page", page)
                wait(0.4)
            picture = shell.window.grabWindow()
            picture.save(str(report.with_suffix(".png")))
            mistakes = [text for text in complaints if ".qml:" in text
                        and not (sys.platform.startswith("linux") and "Shader" in text)]  # no graphics card there
            assert not mistakes, mistakes[:3]
            assert not picture.isNull()
            return f"{len(frames)} frames, {picture.width()} x {picture.height()}"
        finally:
            shell._quitting()
            shell.close()

    results = _run_checks({
        "parts": _imports, "system sound": _system_sound, "key store": _key_store,
        "database": _search, "signatures": _signatures, "interface": interface,
        "start at sign-in": lambda: {None: "not packaged", True: "on", False: "off"}[
            desktop.starts_at_sign_in()]})
    works = all(one["works"] for one in results.values())
    report.write_text(json.dumps({
        "works": works, "system": platform.platform(), "machine": platform.machine(),
        "checks": results, "messages": complaints[:20]}, indent=2), encoding="utf-8")
    return 0 if works else 1
