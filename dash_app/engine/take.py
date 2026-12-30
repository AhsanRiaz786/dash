"""One recording of what the person says, turned into text by the chosen service or by this computer."""

from __future__ import annotations

import threading
from typing import Callable, Dict, List, Optional

from dash_app.core import log
from dash_app.core.settings import Settings
from dash_app.engine import sources, stt
from dash_app.engine.catalog import needed
from dash_app.engine.errors import AnswerError
from dash_app.engine.recorder import Recorder

_log = log.get("take")
_LAST_WORDS = 2.0  # seconds a service gets to hand over the end of a sentence


def trouble(settings: Settings) -> Optional[Dict[str, str]]:
    """Why a recording could not be written down now, in words to show. None when it can be."""
    if stt.stt_needs_local_models(settings):
        if all(model.ready for model in needed(settings.get("audio.model"))):
            return None
        return {"title": "Recording needs the speech files first.", "fix": "One download, once.", "kind": "no_models"}
    if stt.stt_ready(settings):
        return None
    who = settings.get("stt.provider")
    if who == "other":
        return {"title": "Your speech server needs an address and model.",
                "fix": "Check them in Settings, Listening.", "kind": "no_model"}
    where = "Settings, AI account." if who in stt.SHARED_KEY_PROVIDERS else "Settings, Listening."
    return {"title": f"There is no {stt.SHORT_NAMES.get(who, who)} key yet.", "fix": f"Add one in {where}",
            "kind": "no_key"}


def microphone(settings: Settings) -> sources.Source:
    return sources.create("device" if settings.get("audio.source") == "device" else "mic", settings.get("audio.device"))


class Take:
    """`start`, `finish` and `drop` can take a while, so they are never called from the window's own thread."""

    def __init__(self, session, on_words: Callable[[], None] = lambda: None) -> None:
        self._session, self._on_words = session, on_words
        self._recorder, self._line = Recorder(), threading.Lock()
        self._live: Optional[stt.LiveSTT] = None
        self._parts: List[str] = []
        self._saying, self._broken, self._turn = "", False, 0
        self._settled = threading.Event()
        self._names: List[str] = []

    @property
    def on(self) -> bool:
        return self._recorder.on

    @property
    def lost(self) -> bool:
        return self._recorder.lost

    @property
    def full(self) -> bool:
        return self._recorder.full

    @property
    def writes_along(self) -> bool:
        """The words arrive while the person talks."""
        return self._live is not None

    @property
    def words(self) -> str:
        return " ".join([*self._parts, self._saying]).strip()

    def start(self, source: sources.Source, on_level: Callable[[float], None],
              wanted: Callable[[], bool] = lambda: True) -> bool:
        """False when nobody wants it any more by the time the devices are open."""
        with self._line:  # a slow device from before may still be on its way
            if not wanted():
                return False
            self._turn += 1
            self._parts, self._saying, self._broken = [], "", False
            self._settled, turn = threading.Event(), self._turn
            self._names = self._session.names()
            live = self._session.service()
            if live is not None:
                try:
                    live.start(lambda event: self._said(turn, event))
                except AnswerError as error:  # the recording can still be written down afterwards
                    _log.info("No live words while recording: %s", error.kind)
                    live = None
            self._live = live
            try:
                if not wanted():
                    self._hang_up()
                    return False
                self._recorder.start(source, on_level, on_block=live.feed if live is not None else None)
            except Exception:
                self._hang_up()
                raise
            return True

    def finish(self) -> str:
        """Stop and return the text. "" when nothing was said."""
        with self._line:
            live, audio, text = self._live, self._recorder.stop(), ""
            if live is not None:
                self._settled.clear()
                try:
                    live.flush()
                    self._settled.wait(_LAST_WORDS)
                finally:
                    self._hang_up()
                text = "" if self._broken else self.words
        return text or self._session.write_down(audio)

    def expect(self, names: List[str]) -> None:
        """Names that turned up after the recording began."""
        live = self._live
        if live is not None and names != self._names:
            self._names = names
            live.expect(names)

    def drop(self) -> None:
        with self._line:
            self._recorder.stop()
            self._hang_up()

    def _hang_up(self) -> None:
        self._turn += 1  # what still arrives belongs to nobody
        live, self._live = self._live, None
        if live is not None:
            live.stop()

    def _said(self, turn: int, event: stt.TranscriptEvent) -> None:
        if turn != self._turn:
            return
        if event.kind == "interim":
            self._saying = event.text
        elif event.kind == "final":
            self._parts, self._saying = [*self._parts, event.text], ""
            self._settled.set()
        elif event.kind == "error":  # the whole recording is still here to be written down
            self._broken = True
            self._settled.set()
        else:
            return
        self._on_words()
