"""Every company Dash can ask, and everything that can go wrong with one."""

import re
import threading

import pytest
import mock_provider

from dash_app.core import keys, spec
from dash_app.core.companies import ADDED, COMPANIES
from dash_app.engine import answers, errors, providers
from dash_app.engine.answers import Answerer, reserves
from dash_app.engine.errors import AnswerError
from dash_app.engine.providers import Message, Request

ASK = [Message("system", "Help."), Message("user", "What is a hash table?")]
PICTURE = [Message("system", "Help."), Message("user", "What is a hash table?", ("image/png", "AAAA"))]


def last() -> dict:
    return mock_provider.Handler.requests[-1]


def at(provider: str, name: str) -> str:
    return f"{provider}/at/{name}/v1"


@pytest.fixture
def with_all(settings, provider):
    """Every company answers on this computer."""
    settings.update({f"{name}.url": at(provider, name) for name in ADDED})
    return settings


# -- everybody can be asked ----------------------------------------------------------------

@pytest.mark.parametrize("name", ADDED)
@pytest.mark.parametrize("key", ["mock-good-key", "mock-picky-key"])
def test_every_company_answers(provider, name, key):
    seen = []
    answer = providers.stream(Request(name, at(provider, name), COMPANIES[name].model, key), PICTURE, seen.append)
    assert answer.startswith("A hash table turns") and seen[-1].strip() == answer
    assert key not in last()["path"]  # a key is never part of an address


def test_claude_is_asked_in_its_own_way(provider):
    talk = [*ASK, Message("assistant", "A list."), Message("user", "And a tree?", ("image/png", "AAAA"))]
    providers.stream(Request("claude", at(provider, "claude"), "claude-opus-5-6", "mock-good-key"), talk, lambda _t: None)
    body, headers = last()["body"], {name.lower(): value for name, value in last()["headers"].items()}
    assert last()["path"].endswith("/v1/messages") and body["system"] == "Help."
    assert [one["role"] for one in body["messages"]] == ["user", "assistant", "user"]
    assert body["messages"][-1]["content"][0]["source"] == {"type": "base64", "media_type": "image/png", "data": "AAAA"}
    assert "temperature" not in body and body["fallbacks"] == "default" and "server-side-fallback" in headers["anthropic-beta"]
    assert headers["x-api-key"] == "mock-good-key" and headers["anthropic-version"] and "authorization" not in headers
    providers.stream(Request("claude", at(provider, "claude"), "claude-haiku-4-5", "mock-good-key"), ASK, lambda _t: None)
    assert "output_config" not in last()["body"] and "fallbacks" not in last()["body"]


def test_only_command_code_gets_a_visit_number(provider):
    for name in ("commandcode", "deepseek"):
        providers.stream(Request(name, at(provider, name), "m", "mock-good-key"), ASK, lambda _t: None)
        assert ("commandcode-session-id" in map(str.lower, last()["headers"])) is (name == "commandcode")


@pytest.mark.parametrize("name", ADDED)
def test_a_wrong_key_is_noticed_and_a_good_one_brings_models(provider, name):
    with pytest.raises(AnswerError) as caught:
        providers.models(name, at(provider, name), "mock-bad-key")
    assert caught.value.kind == "bad_key"
    found = providers.models(name, at(provider, name), "mock-good-key")
    assert found and not re.search(r"4o|-pro\b.*sol|sol-pro|realtime|embed|:batch|free$(?<!openrouter/free)", " ".join(found))
    assert name != "commandcode" or found == ["gpt-6.1-terra"]


def test_pictures_go_to_a_model_that_can_see(with_all):
    keys.put("deepseek", "mock-good-key", "")
    keys.put("deepseek", "mock-good-key", answers.site(with_all.get("deepseek.url")))
    with_all.update({"provider": "deepseek", "deepseek.model": "deepseek-v4-pro"})
    Answerer(with_all).ask(ASK, "text", lambda _t: None)
    assert last()["body"]["model"] == "deepseek-v4-pro"
    Answerer(with_all).ask(PICTURE, "image", lambda _t: None)
    assert last()["body"]["model"] == "deepseek-flash"


def test_the_table_is_complete():
    assert set(COMPANIES) <= set(spec.PROVIDERS) and set(COMPANIES) <= set(keys.NAMES)
    for name, one in COMPANIES.items():
        assert one.model in [model[0] for model in one.models] and spec.BY_KEY[f"{name}.url"].default == one.url
        for address in (one.url, one.page, one.money, one.listing or one.url):
            assert address.startswith("https://")
        assert all(re.search(one.keeps, model[0]) for model in one.models)
        assert not one.blind or one.sees not in one.blind


# -- what can go wrong ---------------------------------------------------------------------

@pytest.mark.parametrize("status, said, kind", [
    (402, "", "quota"), (429, "insufficient_quota", "quota"), (429, "{'code': 'credit_balance_exhausted'}", "quota"),
    (429, "project_spend_limit_exceeded", "quota"), (400, "Your credit balance is too low", "quota"),
    (429, "{'error_code': 'enforced_spend_limit_reached'}", "quota"),
    (429, "GenerateRequestsPerDayPerProjectPerModel-FreeTier", "daily"), (429, "quota_exceeded", "daily"),
    (429, "free-models-per-day", "daily"), (429, "You exceeded your current quota, please check your plan and billing details", "limit"),
    (429, "rate_limit_exceeded", "limit"), (429, "slow_down", "busy"), (529, "", "busy"), (503, "The model is overloaded", "busy"),
    (503, "", "server"), (500, "", "server"), (504, "", "timeout"), (408, "", "timeout"),
    (401, "", "bad_key"), (403, "", "bad_key"), (400, "API key not valid", "bad_key"), (400, "session needs a workspace", "bad_key"),
    (403, "Country, region, or territory not supported", "region"), (403, "content_policy_violation", "blocked"),
    (404, "", "model_gone"), (400, "model_not_found", "model_gone"), (400, "decommissioned", "model_gone"),
    (413, "", "too_big"), (400, "context_length_exceeded", "too_big"), (400, "prompt is too long", "too_big"), (418, "", "rejected")])
def test_each_failure_has_its_own_words(status, said, kind):
    problem = errors.from_status("Groq", status, said)
    assert problem.kind == kind and problem.message.endswith(".") and problem.fix.endswith(".")
    assert not said or said not in problem.message + problem.fix  # what a server says is never shown


@pytest.mark.parametrize("wait, words", [(0.4, "1 second"), (12.2, "13 seconds"), (80, "80 seconds"), (200, "4 minutes"), (1500, "25 minutes")])
def test_it_says_how_long_to_wait(wait, words):
    assert f"in {words}," in errors.from_status("Groq", 429, "", wait).fix


@pytest.mark.parametrize("name", list(COMPANIES))
@pytest.mark.parametrize("key, kind", [
    ("mock-credit-key", "quota"), ("mock-daily-key", "daily"), ("mock-busy-key", "busy"), ("mock-region-key", "region"),
    ("mock-limit-key", "limit"), ("mock-bad-key", "bad_key"), ("mock-broken-key", "server"), ("mock-break-key", "timeout"),
    ("mock-empty-key", "empty"), ("", "no_key"), ("two words", "bad_key")])
def test_every_failure_of_every_company(provider, name, key, kind):
    url = f"{provider}/openai/v1" if name == "groq" else f"{provider}/v1beta" if name == "gemini" else at(provider, name)
    with pytest.raises(AnswerError) as caught:
        providers.stream(Request(name, url, "m", key), ASK, lambda _t: None)
    assert caught.value.kind == kind
    assert key != "mock-daily-key" or "3 hours" in caught.value.fix


def test_when_only_one_can_answer_a_busy_one_is_asked_again(with_all, monkeypatch):
    monkeypatch.setattr(answers, "_PATIENCE", (0.01,))
    keys.put("groq", "mock-busy-key")
    real, asked = providers.stream, []

    def stream(request, *more):
        asked.append(request.provider)
        if len(asked) == 2:
            keys.put("groq", "mock-good-key")
            request = Request(**{**request.__dict__, "key": "mock-good-key"})
        return real(request, *more)

    monkeypatch.setattr(providers, "stream", stream)
    assert Answerer(with_all).ask(ASK, "voice", lambda _t: None).text and asked == ["groq", "groq"]


def test_a_failure_says_whose_it_was(with_all, monkeypatch):
    monkeypatch.setattr(answers, "_PATIENCE", ())
    keys.put("groq", "mock-credit-key")
    with pytest.raises(AnswerError) as caught:
        Answerer(with_all).ask(ASK, "voice", lambda _t: None)
    assert (caught.value.kind, caught.value.provider) == ("quota", "groq")


def test_waiting_ends_when_the_person_stops_it(with_all, monkeypatch):
    monkeypatch.setattr(answers, "_PATIENCE", (30,))
    keys.put("groq", "mock-busy-key")
    cancel = threading.Event()
    threading.Timer(0.3, cancel.set).start()
    assert Answerer(with_all).ask(ASK, "voice", lambda _t: None, cancel).text == ""


# -- nobody is asked by surprise -----------------------------------------------------------

def test_a_key_that_was_saved_for_speech_answers_nothing_by_itself(with_all):
    keys.put("groq", "mock-limit-key")
    keys.put("openai", "mock-good-key", answers.site(with_all.get("openai.url")))
    assert reserves(with_all) == []
    with pytest.raises(AnswerError):
        Answerer(with_all).ask(ASK, "voice", lambda _t: None)
    with_all.set("openai.model", "gpt-6.1-terra")
    assert Answerer(with_all).ask(ASK, "voice", lambda _t: None).provider == "openai"


def test_with_a_server_of_ones_own_no_company_is_asked(with_all):
    keys.put("claude", "mock-good-key", answers.site(with_all.get("claude.url")))
    with_all.update({"provider": "ollama", "ollama.url": "http://127.0.0.1:9", "claude.model": "claude-opus-5-6"})
    with pytest.raises(AnswerError):
        Answerer(with_all).ask(ASK, "text", lambda _t: None)
    assert not mock_provider.Handler.requests


def test_resetting_keeps_who_answers(with_all):
    with_all.update({"provider": "claude", "claude.model": "claude-sonnet-5-6"})
    with_all.reset("")
    assert (with_all.get("provider"), with_all.get("claude.model")) == ("claude", "claude-sonnet-5-6")
