"""Crash reports. Nothing is sent before the person said yes, and never a word of theirs.

A report is put together from a short list of facts: the kind of error, the places in the
code it went through, and the versions. The error's own message stays here, because it may
quote a question, a file name or an address.
"""

from __future__ import annotations

import json
import logging
import platform
import re
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import PurePath
from typing import Any, Dict, List, Tuple
from urllib.parse import urlsplit

import dash_app
from dash_app.core import log, paths

# Where reports go: the public address of the project that collects them. It can only receive.
# Empty it, and Dash does not offer reports and can send none.
ADDRESS = "https://824df2faf1b11f8ac9a3a1937bd5dd61@o4511626080092160.ingest.de.sentry.io/4512698810630224"

_log = log.get("reports")
_DAY, _MOST = 86_400, 5     # the same crash once a day, and never more than five in all
_STEPS = 30
_settings: Any = None
_lock = threading.Lock()


def possible() -> bool:
    return bool(_target())


def _target() -> Tuple[str, ...]:
    """The web address and the public key, or nothing when the address makes no sense."""
    parts = urlsplit(ADDRESS)
    project = parts.path.strip("/")
    safe = parts.scheme == "https" or parts.hostname == "127.0.0.1"
    if not (safe and parts.hostname and parts.username and project.isdigit()):
        return ()
    port = f":{parts.port}" if parts.port else ""
    return f"{parts.scheme}://{parts.hostname}{port}/api/{project}/envelope/", parts.username


def _place(file: str) -> str:
    """The file inside Dash or a library, never the folder it lies in: that holds a name."""
    parts = PurePath(file.replace("\\", "/")).parts
    for mark, keep in (("site-packages", 1), ("dash_app", 0)):
        if mark in parts:
            start = len(parts) - 1 - parts[::-1].index(mark) + keep
            return "/".join(parts[start:])
    return parts[-1] if parts else "?"


def build(error: BaseException) -> Dict[str, Any]:
    """Everything that is sent, and nothing else."""
    steps, trace = [], error.__traceback__
    while trace:
        code = trace.tb_frame.f_code
        place = _place(code.co_filename)
        steps.append({"filename": place, "function": code.co_name, "lineno": trace.tb_lineno,
                      "in_app": place.startswith("dash_app/")})
        trace = trace.tb_next
    return {
        "event_id": uuid.uuid4().hex,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": "python", "level": "error",
        "release": f"dash@{dash_app.__version__}",
        "contexts": {"os": {"name": {"Darwin": "macOS"}.get(platform.system(), platform.system()),
                            "version": platform.mac_ver()[0] or platform.release()}},
        "exception": {"values": [{"type": re.sub(r"\W", "", type(error).__name__)[:60],
                                  "stacktrace": {"frames": steps[-_STEPS:]}}]},
        "sdk": {"name": "dash", "version": dash_app.__version__, "settings": {"infer_ip": "never"}},
    }


def lines(report: Dict[str, Any]) -> List[Dict[str, str]]:
    """The same report for people to read. Every fact in it has a line."""
    wrong = report["exception"]["values"][0]
    steps, system = wrong["stacktrace"]["frames"], report["contexts"]["os"]
    return [
        {"name": "What broke", "value": wrong["type"]},
        {"name": "Where in the code", "value": "\n".join(f"{one['filename']}, line {one['lineno']}, {one['function']}" for one in steps)},
        {"name": "Dash", "value": report["release"].partition("@")[2]},
        {"name": "System", "value": f"{system['name']} {system['version']}"},
        {"name": "When", "value": report["timestamp"].replace("T", " ").replace("Z", " UTC")},
        {"name": "Report number", "value": report["event_id"]},
    ]


def sample() -> List[Dict[str, str]]:
    """A real report about an error made on purpose. It is shown and never sent."""
    try:
        json.loads("{")
    except ValueError as error:
        return lines(build(error))
    return []


def _new(report: Dict[str, Any]) -> bool:
    """True when this crash was not reported today and the day is not full."""
    wrong = report["exception"]["values"][0]
    last = (wrong["stacktrace"]["frames"] or [{}])[-1]
    name = f"{report['release']} {wrong['type']} {last.get('filename')} {last.get('lineno')}"
    file, now = paths.data_dir() / "reports.json", time.time()
    with _lock:
        try:
            sent = {str(k): float(v) for k, v in json.loads(file.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError, AttributeError, TypeError):
            sent = {}
        sent = {k: v for k, v in sent.items() if 0 <= now - v < _DAY}
        if name in sent or len(sent) >= _MOST:
            return False
        sent[name] = now
        file.write_text(json.dumps(sent), encoding="utf-8")
    return True


def _send(report: Dict[str, Any]) -> None:
    import requests

    target = _target()
    if not target:
        return
    body = "\n".join(json.dumps(part) for part in (
        {"event_id": report["event_id"], "sent_at": report["timestamp"]}, {"type": "event"}, report))
    try:
        requests.post(target[0], data=body.encode(), timeout=(3, 5), allow_redirects=False, headers={
            "Content-Type": "application/x-sentry-envelope", "User-Agent": "dash",
            "X-Sentry-Auth": f"Sentry sentry_version=7, sentry_client=dash/{dash_app.__version__}, sentry_key={target[1]}"})
    except requests.RequestException as error:
        _log.info("A crash report did not get through: %s", type(error).__name__)


def tell(error: BaseException) -> None:
    """Send a report about this error, if the person agreed to that."""
    try:
        if _settings is None or not possible() or not _settings.get("help.reports"):
            return
        if not isinstance(error, Exception):  # closing Dash is no crash
            return
        report = build(error)
        if _new(report):
            # Not a daemon: when the crash ends Dash, the few seconds for this are still there.
            threading.Thread(target=_send, args=(report,), name="report").start()
    except Exception as fault:  # a report must never be the thing that breaks
        _log.info("A crash report could not be made: %s", type(fault).__name__)


class _Listener(logging.Handler):
    """Hears of every error that Dash caught and wrote down."""

    def emit(self, record: logging.LogRecord) -> None:
        if record.exc_info and record.exc_info[1] is not None:
            tell(record.exc_info[1])


def install(settings: Any) -> None:
    """From now on, every crash passes through here."""
    global _settings
    first, _settings = _settings is None, settings
    if not first:
        return
    logging.getLogger("dash").addHandler(_Listener(level=logging.ERROR))
    crash, thread = sys.excepthook, threading.excepthook

    def crashed(kind: Any, error: Any, trace: Any) -> None:
        crash(kind, error, trace)
        tell(error)

    def thread_crashed(args: Any) -> None:
        thread(args)
        if args.exc_value is not None:
            tell(args.exc_value)

    sys.excepthook, threading.excepthook = crashed, thread_crashed
