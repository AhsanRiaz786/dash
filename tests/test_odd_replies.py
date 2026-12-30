"""A provider that answers in an unexpected way, or not at all."""

import time

import pytest

from dash_app.engine import providers
from dash_app.engine.providers import Message, Request

ASK = [Message("user", "Hello")]


def test_only_signs_of_life_are_not_an_answer(monkeypatch):
    class Reply:
        status_code, headers = 200, {}
        __enter__ = lambda self: self
        __exit__ = lambda self, *_: False

    def blocks(_reply):
        while True:
            time.sleep(0.02)
            yield b": still here\n\n"

    monkeypatch.setattr(providers, "_blocks", blocks)
    monkeypatch.setattr(providers.requests.Session, "post", lambda *_a, **_k: Reply())
    before = time.monotonic()
    with pytest.raises(providers.errors.AnswerError) as problem:
        providers.stream(Request("groq", "http://x/v1", "m", "k", timeout=1), [Message("user", "Hi")], lambda _t: None)
    assert problem.value.kind == "timeout" and time.monotonic() - before < 3


@pytest.mark.parametrize("delta, text", [
    (None, ""), ([], ""), ("words", ""), ({"content": None}, ""), ({"content": 5}, ""),
    ({"content": [{"type": "text", "text": "In "}, {"text": "parts"}]}, "In parts")])
def test_odd_replies_are_read_or_passed_over(delta, text):
    event = {"choices": [{"delta": delta}]}
    assert providers._delta("other", event) == text
    providers._alive("other", event), providers._ending("other", event)


def test_a_fault_with_one_provider_lets_the_next_one_answer(settings, monkeypatch):
    from dash_app.core import keys
    from dash_app.engine.answers import Answerer
    real = providers.stream

    def stream(request, *rest):
        if request.provider == "groq":
            raise ValueError("a reply nobody expected")
        return real(request, *rest)

    monkeypatch.setattr(providers, "stream", stream)
    keys.put("groq", "mock-good-key")
    keys.put("gemini", "mock-good-key")
    answer = Answerer(settings).ask([Message("user", "What is a queue?")], "voice", lambda _t: None)
    assert answer.provider == "gemini" and answer.fell_back == "groq"
def test_no_proxy_reads_what_goes_to_ones_own_computer(monkeypatch, provider):
    for name in ("HTTP_PROXY", "http_proxy", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")
    for name in ("NO_PROXY", "no_proxy"):
        monkeypatch.delenv(name, raising=False)
    assert providers.models("ollama", provider)
    assert providers.stream(Request("ollama", provider, "m"), ASK, lambda _t: None)
