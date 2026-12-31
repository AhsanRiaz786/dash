"""Pick a provider, ask it, and move to the next one when it fails."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Union

from dash_app.core import keys, log, reports, spec
from dash_app.core.address import at_home, here, nearby, site
from dash_app.core.companies import ADDED, COMPANIES
from dash_app.core.settings import Settings
from dash_app.engine import errors, providers
from dash_app.engine.errors import AnswerError
from dash_app.engine.providers import Message, Request, in_cloud

_log = log.get("answers")
_PATIENCE = (1.2,)  # seconds before everybody is asked once more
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


def private(settings: Settings) -> bool:
    """Surely nobody but the person's own machines sees a question. Only then may Dash say so."""
    first = settings.get("provider")
    return at_home(settings.get(f"{first}.url")) and not (first == "ollama" and in_cloud(settings.get("ollama.model")))


def saved_key(settings: Settings, name: str) -> str:
    """Empty when the key was saved for another server than the one in the settings now."""
    entry = f"{name.split('_')[0]}.url"
    now, meant = site(settings.get(entry)), {keys.owner(name)}
    if name != "other":  # these always belong to their company, and may pass through a helper on this computer
        meant |= {site(spec.BY_KEY[entry].default), now if here(settings.get(entry)) else ""}
    return keys.get(name) if now and now in meant else ""


def key_goes_along(settings: Settings, entry: str) -> None:
    """The person gave Groq or Gemini another address, so the saved keys are meant for it now."""
    for name in keys.NAMES:
        if name != "other" and f"{name.split('_')[0]}.url" == entry and (key := keys.get(name)):
            keys.put(name, key, site(settings.get(entry)))


def reserves(settings: Settings) -> List[str]:
    """Who else could be asked. A key that was only saved for speech does not count until its company was chosen."""
    first = settings.get("provider")
    return [name for name in (*COMPANIES, "other") if name != first
            and (settings.get("other.model") if name == "other" else saved_key(settings, name)
                 or (name == "groq" and saved_key(settings, "groq_backup")))
            and (name not in ADDED or settings.get(f"{name}.model"))]


def model_of(settings: Settings, name: str) -> str:
    """The model that was chosen, or the one Dash begins with."""
    return settings.get(f"{name}.model") or (COMPANIES[name].model if name in COMPANIES else "")


class Answerer:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def ready(self) -> bool:
        """At least one provider has what it needs."""
        first = self._settings.get("provider")
        if first in ("ollama", "other"):
            works = bool(self._settings.get("ollama.works" if first == "ollama" else "other.model"))
        else:
            works = any(saved_key(self._settings, name) for name in keys.NAMES if name.split("_")[0] == first)
        return works or not stays_here(self._settings) and any(name != "other" for name in reserves(self._settings))

    def _requests(self, provider: str, purpose: str) -> List[Request]:
        """The ways to ask one provider. Groq can have a second key in reserve."""
        get = self._settings.get
        common = {"provider": provider, "url": get(f"{provider}.url"),
                  "max_tokens": get("answer.max_tokens"),
                  "creativity": get("answer.creativity"), "timeout": get("answer.timeout")}
        if purpose == "notes":  # long, exact, and nobody waits for it
            common.update(max_tokens=max(3000, common["max_tokens"]), creativity=0.0, timeout=max(90, common["timeout"]))
        if provider == "ollama":
            return [Request(model=get("ollama.model"), **common)]
        if provider == "other":
            return [Request(model=get("other.model"), key=saved_key(self._settings, "other"), **common)]
        if provider == "gemini":
            model = get("gemini.fast_model") if purpose == "voice" else get("gemini.model")
            return [Request(model=model, key=saved_key(self._settings, "gemini"), **common)]
        if provider in ADDED:
            company, model = COMPANIES[provider], model_of(self._settings, provider)
            if purpose == "image" and model in company.blind:
                model = company.sees
            return [Request(model=model, key=saved_key(self._settings, provider), **common)]
        model = get("groq.vision_model") if purpose == "image" else get("groq.model")
        saved = [key for key in (saved_key(self._settings, "groq"), saved_key(self._settings, "groq_backup")) if key]
        return [Request(model=model, key=key, **common) for key in saved or [""]]

    def _order(self) -> List[str]:
        first = self._settings.get("provider")
        if stays_here(self._settings) or not self._settings.get("provider.fallback"):
            return [first]
        return [first, *(name for name in reserves(self._settings) if name != "other" or saved_key(self._settings, name))]

    def ask(self, messages: Union[Sequence[Message], Build], purpose: str,
            on_text: Callable[[str], None], cancel: Optional[threading.Event] = None) -> Answer:
        """`purpose` is voice, text, image, practice or notes. Raises the first real problem."""
        started = time.perf_counter()
        first_problem: Optional[AnswerError] = None
        first_provider = ""
        # Decided once, so that a change of settings in this moment cannot send it elsewhere.
        plan = [(provider, self._requests(provider, purpose)) for provider in self._order()]
        own = all(at_home(one.url) and not (provider == "ollama" and in_cloud(one.model))
                  for provider, asks in plan for one in asks)
        if callable(messages):
            messages = messages(own)
        tries = [(provider, request) for provider, requests in plan for request in requests]
        left = _PATIENCE
        while tries:
            provider, request = tries.pop(0)
            try:
                text = providers.stream(request, messages, on_text, cancel)
                return Answer(text, provider, time.perf_counter() - started, first_provider, own)
            except AnswerError as problem:
                _log.warning("%s failed: %s", provider, problem.kind)
                problem.provider = provider
                if first_problem is None:
                    first_problem, first_provider = problem, provider
                if problem.kind == "blocked":  # a refusal is an answer, so nobody else is asked
                    raise
            except Exception as fault:  # an odd reply must not keep the next one from trying
                _log.warning("%s sent something odd: %s", provider, type(fault).__name__)
                reports.tell(fault)
                if first_problem is None:
                    first_problem, first_provider = errors.odd(providers.NAMES[provider]), provider
                    first_problem.provider = provider
            if not tries and left and first_problem.kind in ("busy", "server"):
                # Nobody else is left, and this often passes in a moment.
                pause, left = left[0], left[1:]
                (cancel or threading.Event()).wait(pause)
                first_problem, first_provider = None, ""
                tries = [(name, one) for name, asks in plan for one in asks]
            if cancel is not None and cancel.is_set():
                return Answer("", provider, time.perf_counter() - started)
        raise first_problem or errors.no_key("provider")
