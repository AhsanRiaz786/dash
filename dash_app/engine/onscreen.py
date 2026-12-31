"""Names and terms on the screen, so that Dash hears them right. Off until the person switches it on.

A picture goes to the model that answers, never more than a few times in a while, and only the names stay.
"""

from __future__ import annotations

import hashlib
import re
import threading
import time
from typing import Callable, List, Optional, Tuple

from dash_app.core import log, reports
from dash_app.core.settings import Settings
from dash_app.engine import prompts
from dash_app.engine.answers import Answerer

_log = log.get("onscreen")
MOST = 25
_FIRST, _LONGEST = 30.0, 240.0      # seconds until the next look. Twice as long each time nothing was new.
_LEAD = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s*")


def read(answer: str) -> List[str]:
    """One name on each line. Sentences and the like are left out."""
    names = []
    for line in answer.splitlines():
        name = " ".join(_LEAD.sub("", line).strip(" \t\"'`*.,;:").split())
        if 2 <= len(name) <= 40 and len(name.split()) <= 4 and re.search(r"[^\W\d_]", name) and name.upper() != "NONE":
            names.append(name)
    return list(dict.fromkeys(names))[:MOST]


class OnScreen:
    def __init__(self, settings: Settings, answerer: Answerer,
                 look: Callable[[], Optional[Tuple[str, str]]]) -> None:
        self._settings, self._answerer, self._look = settings, answerer, look
        self.names: List[str] = []
        self._seen, self._next, self._wait = "", 0.0, _FIRST
        self._thread: Optional[threading.Thread] = None
        self._cancel = threading.Event()

    @property
    def on(self) -> bool:
        return bool(self._settings.get("audio.context"))

    def begin(self) -> None:
        """Another meeting. The names of the last one would only be in the way."""
        self._cancel.set()
        self._cancel, self.names = threading.Event(), []
        self._seen, self._next, self._wait = "", 0.0, _FIRST

    def end(self) -> None:
        self._cancel.set()

    def follow(self, spoken: bool) -> None:
        """Called all the time while Dash listens. Looks at once, and later only while people talk."""
        if not self.on:
            self.names = []
            return
        now = time.monotonic()
        first = not self._next
        if now < self._next or not (first or spoken) or self._thread and self._thread.is_alive():
            return
        self._next = now + self._wait
        self._thread = threading.Thread(target=self._read, args=(self._cancel,), name="on-screen", daemon=True)
        self._thread.start()

    def _read(self, cancel: threading.Event) -> None:
        try:
            picture = self._look()
            mark = hashlib.sha256(picture[1].encode()).hexdigest() if picture else ""
            if not picture or mark == self._seen or cancel.is_set():
                self._wait = min(_LONGEST, self._wait * 2)
                return
            answer = self._answerer.ask(prompts.names(*picture), "image", lambda _text: None, cancel)
            names = read(answer.text)
            if cancel.is_set() or not self.on:
                return
            fresh = set(names) - set(self.names)
            self._seen, self._wait = mark, _FIRST if fresh else min(_LONGEST, self._wait * 2)
            # What was there a moment ago may still be talked about.
            self.names = list(dict.fromkeys([*names, *self.names]))[:MOST]
        except Exception as error:  # hearing goes on without them
            _log.warning("The names on the screen could not be read: %s", getattr(error, "kind", type(error).__name__))
            if not hasattr(error, "kind"):      # with one, the service was away or busy
                reports.tell(error)
            self._wait = min(_LONGEST, self._wait * 2)
        finally:
            self._next = max(self._next, time.monotonic() + self._wait)
