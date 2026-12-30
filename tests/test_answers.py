import json
import threading
import time

import pytest

from dash_app.core import keys
from dash_app.engine import providers
from dash_app.engine.answers import Answerer
from dash_app.engine.errors import AnswerError
from dash_app.engine.practice import OWN, Deck, Own, feedback, read_questions
from dash_app.engine.prompts import image, practice, question
from dash_app.engine.providers import Message, Request

ASK = [Message("system", "Help."), Message("user", "What is a hash table?")]


@pytest.mark.parametrize("name,path", [
    ("groq", "/openai/v1"), ("gemini", "/v1beta"), ("ollama", "")])
def test_streams_from_every_provider(provider, name, path):
    seen = []
    request = Request(name, provider + path, "any-model", "mock-good-key")
    answer = providers.stream(request, ASK, seen.append)
    assert answer.startswith("A hash table turns")
    assert len(seen) > 20 and seen[-1].strip() == answer
    assert providers.models(name, provider + path, "mock-good-key")


@pytest.mark.parametrize("key,kind", [
    ("", "no_key"), ("mock-bad-key", "bad_key"), ("mock-limit-key", "limit"),
    ("mock-broken-key", "server"), ("mock-empty-key", "empty")])
def test_failures_are_named(provider, key, kind):
    with pytest.raises(AnswerError) as caught:
        providers.stream(Request("groq", f"{provider}/openai/v1", "m", key), ASK, lambda _t: None)
    assert caught.value.kind == kind and caught.value.message and caught.value.fix


def test_offline_and_retired_models_are_named(provider):
    with pytest.raises(AnswerError) as caught:
        providers.stream(Request("groq", "http://127.0.0.1:9", "m", "k"), ASK, lambda _t: None)
    assert caught.value.kind == "offline"
    with pytest.raises(AnswerError) as caught:
        providers.stream(Request("gemini", f"{provider}/v1beta", "retired-1", "k"),
                         ASK, lambda _t: None)
    assert caught.value.kind == "model_gone"


def test_accents_and_dashes_arrive_intact(provider, monkeypatch):
    import mock_provider
    monkeypatch.setattr(mock_provider, "pick", lambda *_a: "Café — naïve ✓ 你好")
    request = Request("groq", f"{provider}/openai/v1", "m", "mock-good-key")
    assert providers.stream(request, ASK, lambda _t: None) == "Café — naïve ✓ 你好"


def test_moves_to_the_reserve_key_then_the_other_provider(settings):
    keys.put("groq", "mock-limit-key")
    keys.put("groq_backup", "mock-good-key")
    assert Answerer(settings).ask(ASK, "voice", lambda _t: None).provider == "groq"
    keys.put("groq_backup", "mock-bad-key")
    keys.put("gemini", "mock-good-key")
    answer = Answerer(settings).ask(ASK, "voice", lambda _t: None)
    assert (answer.provider, answer.fell_back) == ("gemini", "groq")


def test_reports_the_first_problem_and_never_invents_an_answer(settings):
    keys.put("groq", "mock-bad-key")
    settings.set("provider.fallback", False)
    keys.put("gemini", "mock-good-key")
    with pytest.raises(AnswerError) as caught:
        Answerer(settings).ask(ASK, "voice", lambda _t: None)
    assert caught.value.kind == "bad_key"


def test_can_be_cancelled(settings):
    keys.put("groq", "mock-good-key")
    cancel = threading.Event()
    answer = Answerer(settings).ask(ASK, "voice", lambda _t: cancel.set(), cancel)
    assert len(answer.text) < 60


def test_request_shapes_match_each_model(provider):
    import mock_provider
    picture = image("image/png", "QUJD", history=[], length="short")
    for name, path, model in (("groq", "/openai/v1", "openai/gpt-oss-120b"),
                              ("groq", "/openai/v1", "qwen/qwen3.8-27b"),
                              ("gemini", "/v1beta", "gemini-3.8-flash")):
        providers.stream(Request(name, provider + path, model, "mock-good-key"),
                         picture, lambda _t: None)
    oss, qwen, gemini = (item["body"] for item in mock_provider.Handler.requests)
    assert oss["reasoning_effort"] == "low" and oss["max_completion_tokens"] == 1624
    assert qwen["messages"][-1]["content"][1]["image_url"]["url"].endswith("QUJD")
    assert "temperature" not in gemini["generationConfig"]
    assert gemini["contents"][-1]["parts"][1]["inline_data"]["data"] == "QUJD"


def test_prompts_use_the_right_material():
    common = dict(about="Built Flight.", history=[], style="points", length="short")
    personal = question("Tell me about yourself", personal=True, passages=["Led a team"], **common)
    assert "Built Flight." in personal[0].text and "Led a team" in personal[0].text
    technical = question("What is TCP?", personal=False, passages=["TCP note"], **common)
    assert "TCP note" in technical[-1].text and "Built Flight." not in technical[0].text


def test_practice_deals_without_repeats_and_reads_feedback():
    deck = Deck()
    topic = deck.topics[0]
    dealt = [deck.next(topic).text for _ in range(8)]
    assert len(set(dealt)) == 8
    assert "WORKED" in practice("q", "a")[0].text
    assert feedback("**WORKED:** Clear.\nIMPROVE: Add cost.\nTRY: Say this.") == {
        "worked": "Clear.", "improve": "Add cost.", "try": "Say this."}
    assert feedback("Good job")["improve"] == "Good job"


def test_own_questions_are_read_kept_and_dealt():
    found = read_questions("1. What is a queue? | Order, use\n- Why Python?\n\nok\n**How do you test?**")
    assert [(q.text, q.listen_for) for q in found] == [
        ("What is a queue?", "Order, use"), ("Why Python?", ""), ("How do you test?", "")]
    own = Own()
    assert own.add(found) == 3 and own.add(found) == 0
    deck = Deck(Own())  # read back from the file
    assert {deck.next(OWN).text for _ in range(3)} == {q.text for q in found}
    own.remove(0)
    assert len(Own().questions) == 2


def test_any_openai_style_server_works_with_and_without_a_key(settings, provider):
    settings.update({"provider": "other", "other.url": provider + "/other/v1", "provider.fallback": False})
    with pytest.raises(AnswerError) as problem:
        Answerer(settings).ask(ASK, "voice", lambda _t: None)
    assert problem.value.kind == "no_model" and not Answerer(settings).ready()
    assert providers.models("other", provider + "/other/v1") == ["mock-large", "mock-small"]
    settings.set("other.model", "mock-small")
    assert Answerer(settings).ready()
    # This server refuses the older name for the length limit; Dash uses the newer one.
    assert Answerer(settings).ask(ASK, "voice", lambda _t: None).provider == "other"


def test_the_goal_reaches_answers_and_feedback():
    common = dict(passages=[], about="", history=[], style="spoken", length="short")
    assert "Backend role" in question("What is TCP?", personal=False, goal="Backend role", **common)[0].text
    assert "preparing for" not in question("What is TCP?", personal=False, **common)[0].text
    assert "Backend role" in practice("q", "a", "Backend role")[0].text


def test_ollama_never_hands_a_question_to_someone_else(settings):
    keys.put("groq", "mock-good-key")
    settings.update({"provider": "ollama", "ollama.url": "http://127.0.0.1:9"})
    with pytest.raises(AnswerError) as problem:
        Answerer(settings).ask([Message("user", "Hello")], "voice", lambda _text: None)
    assert problem.value.message == "Ollama is not running."


def test_a_web_page_and_an_odd_key_are_explained(provider):
    with pytest.raises(AnswerError) as problem:
        providers.models("other", f"{provider}/page")
    assert problem.value.kind == "address"
    with pytest.raises(AnswerError) as problem:
        providers.models("groq", f"{provider}/openai/v1", "mock-good\nkey")
    assert problem.value.kind == "bad_key"


def test_ollama_without_a_model_says_what_to_do(monkeypatch):
    class Reply:
        status_code = 200

        def __init__(self, data):
            self.parts, self.raw = [json.dumps({"object": "list", "data": data}).encode(), b""], self

        def read1(self, *_, **__):
            return self.parts.pop(0)

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    for nothing in ([], None):
        monkeypatch.setattr(providers.requests.Session, "get", lambda *_a, _d=nothing, **_k: Reply(_d))
        with pytest.raises(AnswerError) as problem:
            providers.models("ollama", "http://localhost:11434")
        assert problem.value.kind == "no_model" and "Download one" in problem.value.fix


def test_a_missing_ollama_model_is_named(provider):
    with pytest.raises(AnswerError) as problem:
        providers.stream(Request("ollama", provider, "retired-1"), ASK, lambda _t: None)
    assert problem.value.kind == "no_model" and "retired-1" in problem.value.message


def test_text_appears_as_it_arrives_without_chunks_and_a_stall_is_named():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class Plain(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for word in ("One ", "two "):
                self.wfile.write(b'data: {"choices":[{"delta":{"content":"%s"}}]}\n\n' % word.encode())
                self.wfile.flush()
                time.sleep(0.25)
            time.sleep(1.5)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Plain)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    seen = []
    with pytest.raises(AnswerError) as problem:
        providers.stream(Request("other", f"http://127.0.0.1:{server.server_port}", "m", timeout=1), ASK,
                         lambda text: seen.append((time.monotonic(), text)))
    server.shutdown()
    assert [text for _, text in seen] == ["One ", "One two "] and seen[1][0] - seen[0][0] > 0.15
    assert problem.value.message == "Your provider stopped in the middle of the answer."


def test_key_points_also_shape_selected_text():
    from dash_app.engine.prompts import selection
    shape = dict(about="", history=[], length="medium")
    assert "- " in selection("x", style="points", **shape)[0].text
    assert selection("x", style="points", **shape) != selection("x", style="spoken", **shape)
