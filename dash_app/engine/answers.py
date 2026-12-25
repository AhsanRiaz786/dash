"""Pick a provider, ask it, and move to the next one when it fails."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Union

from dash_app.core import keys, log
from dash_app.core.address import nearby, site
from dash_app.core.settings import Settings
from dash_app.engine import errors, providers
from dash_app.engine.errors import AnswerError
from dash_app.engine.providers import Message, Request

_log = log.get("answers")
Build = Callable[[bool], Sequence[Message]]  # told whether everything stays with the person


@dataclass(frozen=True)
class Answer:
    text: str
    provider: str
    seconds: float
    fell_back: str = ""   # the provider that failed first, if any
    own: bool = False     # no company saw the question

    @property
    def cut(self) -> bool:
        """It reached the length limit before it was finished."""
        return self.text.endswith(providers.CUT)


def _own(settings: Settings, provider: str) -> bool:
    """This address is a machine of the person's own, whatever the provider is called."""
    return provider == "ollama" or nearby(settings.get(f"{provider}.url"))


def stays_here(settings: Settings) -> bool:
    """Questions go to a machine of the person's own, so no company may ever get them instead."""
    return _own(settings, settings.get("provider"))


def saved_key(settings: Settings, name: str) -> str:
    """Empty when the key was saved for another server than the one in the settings now."""
    if name == "other" and settings.get("other.key_for") not in ("", site(settings.get("other.url"))):
        return ""
    return keys.get(name)


class Answerer:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def ready(self) -> bool:
        """At least one provider has what it needs."""
        first, keyed = self._settings.get("provider"), ("groq", "groq_backup", "gemini")
        works = {"ollama": self._settings.get("ollama.works"),
                 "other": bool(self._settings.get("other.model"))}
        if first in works and works[first]:
            return True
        if stays_here(self._settings):
            return any(keys.get(name) for name in keyed if name.startswith(first))
        return any(keys.get(name) for name in keyed)

    def _requests(self, provider: str, purpose: str) -> List[Request]:
        """The ways to ask one provider. Groq can have a second key in reserve."""
        get = self._settings.get
        common = {"provider": provider, "url": get(f"{provider}.url"),
                  "max_tokens": get("answer.max_tokens"),
                  "creativity": get("answer.creativity"), "timeout": get("answer.timeout")}
        if provider == "ollama":
            return [Request(model=get("ollama.model"), **common)]
        if provider == "other":
            return [Request(model=get("other.model"), key=saved_key(self._settings, "other"), **common)]
        if provider == "gemini":
            model = get("gemini.fast_model") if purpose == "voice" else get("gemini.model")
            return [Request(model=model, key=keys.get("gemini"), **common)]
        model = get("groq.vision_model") if purpose == "image" else get("groq.model")
        saved = [key for key in (keys.get("groq"), keys.get("groq_backup")) if key]
        return [Request(model=model, key=key, **common) for key in saved or [""]]

    def _order(self) -> List[str]:
        first = self._settings.get("provider")
        if stays_here(self._settings) or not self._settings.get("provider.fallback"):
            return [first]
        others = [name for name in ("groq", "gemini", "other") if name != first
                  and saved_key(self._settings, name)
                  and (name != "other" or self._settings.get("other.model"))]
        return [first, *others]

    def ask(self, messages: Union[Sequence[Message], Build], purpose: str,
            on_text: Callable[[str], None], cancel: Optional[threading.Event] = None) -> Answer:
        """`purpose` is voice, text, image or practice. Raises the first real problem."""
        started = time.perf_counter()
        first_problem: Optional[AnswerError] = None
        first_provider = ""
        # Decided once, so that a change of settings in this moment cannot send it elsewhere.
        plan = [(provider, self._requests(provider, purpose)) for provider in self._order()]
        own = all(provider == "ollama" or nearby(one.url) for provider, asks in plan for one in asks)
        if callable(messages):
            messages = messages(own)
        for provider, requests in plan:
            for request in requests:
                try:
                    text = providers.stream(request, messages, on_text, cancel)
                    return Answer(text, provider, time.perf_counter() - started, first_provider, own)
                except AnswerError as problem:
                    _log.warning("%s failed: %s", provider, problem.kind)
                    if first_problem is None:
                        first_problem, first_provider = problem, provider
                    if problem.kind == "blocked":  # a refusal is an answer, so nobody else is asked
                        raise
                except Exception as fault:  # an odd reply must not keep the next one from trying
                    _log.warning("%s sent something odd: %s", provider, type(fault).__name__)
                    if first_problem is None:
                        first_problem, first_provider = errors.odd(providers.NAMES[provider]), provider
                if cancel is not None and cancel.is_set():
                    return Answer("", provider, time.perf_counter() - started)
        raise first_problem or errors.no_key("provider")
