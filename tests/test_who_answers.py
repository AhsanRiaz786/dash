"""Which server gets a question, and which key goes with it."""

import mock_provider
import pytest

from dash_app.core import address, keys
from dash_app.engine import answers
from dash_app.engine.answers import Answerer, saved_key, stays_here
from dash_app.engine.errors import AnswerError
from dash_app.engine.providers import Message

ASK = [Message("user", "Hello")]


@pytest.mark.parametrize("name", ["groq", "gemini"])
def test_a_server_of_ones_own_counts_in_every_address_field(settings, monkeypatch, name):
    monkeypatch.setattr(answers, "nearby", address.nearby)
    monkeypatch.setattr(answers, "at_home", address.at_home)
    for one in ("groq", "gemini"):
        keys.put(one, "mock-good-key")
    settings.update({"provider": name, f"{name}.url": "http://127.0.0.1:9/v1"})
    assert stays_here(settings) and Answerer(settings)._order() == [name]
    with pytest.raises(AnswerError) as problem:
        Answerer(settings).ask(ASK, "voice", lambda _t: None)
    assert problem.value.kind == "offline" and not mock_provider.Handler.requests


def test_a_key_is_only_sent_to_the_server_it_was_saved_for(settings):
    keys.put("other", "mock-good-key", address.site("https://one.example/v1"))
    settings.update({"provider": "other", "other.model": "m", "other.url": "https://one.example/v1"})
    assert saved_key(settings, "other") == "mock-good-key"
    settings.set("other.url", "https://one.example/v2")
    assert saved_key(settings, "other") == "mock-good-key"  # the same server
    settings.set("other.url", "https://two.example/v1")
    assert saved_key(settings, "other") == "" == Answerer(settings)._requests("other", "voice")[0].key
    settings.set("provider", "groq")
    assert "other" not in Answerer(settings)._order()


def test_a_reset_does_not_change_who_answers(settings):
    settings.update({"provider": "ollama", "ollama.model": "mine", "answer.max_tokens": 900})
    settings.reset()
    assert settings.get("provider") == "ollama" and settings.get("ollama.model") == "mine"
    assert settings.get("answer.max_tokens") != 900
