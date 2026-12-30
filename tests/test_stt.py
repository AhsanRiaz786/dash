"""Speech services: what goes to them, what comes back, and what happens when they fail."""

from __future__ import annotations

import base64
import json
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable, List
from urllib.parse import parse_qs, urlsplit

import numpy as np
import pytest
from websockets.datastructures import Headers
from websockets.http11 import Response
from websockets.sync.server import serve

from dash_app.core import address, keys, log, spec
from dash_app.core.settings import Settings
from dash_app.engine import errors, providers, stt
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine import question
from dash_app.engine.session import Session
from dash_app.engine.sound import BLOCK, RATE
from dash_app.engine.stt import base as stt_base, clips, elevenlabs, lasting
from dash_app.engine.stt.base import LiveSTT, TranscriptEvent
from mock_provider import Handler, serve as serve_http
from test_interface import app, open_dash  # noqa: F401


def _tone(seconds: float = 0.25, amplitude: float = 0.2) -> np.ndarray:
    t = np.linspace(0.0, seconds, int(RATE * seconds), endpoint=False, dtype=np.float32)
    return (np.sin(2.0 * np.pi * 440.0 * t) * amplitude).astype(np.float32)


def _blocks(seconds: float = 0.24) -> List[np.ndarray]:
    audio = _tone(seconds)
    return [audio[i:i + BLOCK] for i in range(0, len(audio) - BLOCK + 1, BLOCK)]


@contextmanager
def _ws_server(handler: Callable, process_request=None):
    server = serve(handler, "127.0.0.1", 0, process_request=process_request)
    port = server.socket.getsockname()[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=2)


@pytest.fixture
def http_mock():
    Handler.requests = []
    server = serve_http(0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _wait(predicate: Callable[[], bool], timeout: float = 4.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return predicate()


# -- helpers, audio, multilingual & security --------------------------------------------


def test_address_ws_helpers():
    assert address.sound_ws("wss://api.deepgram.com")
    assert address.sound_ws("ws://127.0.0.1:9000/v1")
    assert not address.sound_ws("http://evil.example\\@localhost:11434")
    assert address.to_ws("https://api.elevenlabs.io") == "wss://api.elevenlabs.io"
    assert address.to_ws("http://127.0.0.1:8899") == "ws://127.0.0.1:8899"
    assert address.to_ws("ws://localhost:9000") == "ws://localhost:9000"
    assert address.nearby("ws://example.com")
    assert address.site("ws://localhost/v1") == "ws://localhost:80"


def test_audio_helpers_and_multilingual_cleaning():
    assert stt_base.wav_bytes(np.zeros(RATE, dtype=np.float32)) == b""
    clip = stt_base.wav_bytes(_tone(0.1))
    assert clip.startswith(b"RIFF") and len(clip) > 100
    up = stt_base.resample_16k_to_24k(_tone(0.1))
    assert len(up) == (int(RATE * 0.1) * 3) // 2
    assert stt_base.clean_transcript("um uh", "en") == ""
    assert stt_base.clean_transcript("Thank you for watching", "ur") == ""
    assert stt_base.clean_transcript("میں ٹھیک ہوں", "ur") == "میں ٹھیک ہوں"
    assert stt_base.clean_transcript("こんにちは", "ja") == "こんにちは"
    assert stt_base.clean_transcript(" ".join(["repeat"] * 15), "auto") == ""


def test_log_redacts_all_new_stt_credentials():
    samples = [
        ("sk_abcd1234567890secretkeyvalue", "sk_abcd[hidden]"),
        ("Authorization: Token dgsecretkey1234567890", "Token [hidden]"),
        ("Authorization: Bearer oaisecret123456", "Bearer [hidden]"),
        ("xi-api-key: elevenlabssecretvalue", "xi-api-key: [hidden]"),
        ("x-goog-api-key=geminisecretvalue", "x-goog-api-key=[hidden]"),
        ("gsk_sample9876543210", "gsk_sample[hidden]"),
        ("AIzaSyAB1234567890", "AIzaSyAB[hidden]"),
        ("sk-ab12345678901234", "sk-ab[hidden]"),
    ]
    for raw, expected in samples:
        redacted = log.redact(raw)
        assert expected in redacted, (raw, redacted)


def test_reset_keeps_stt_provider_model_and_urls(private_home):
    settings = Settings()
    settings.set("stt.provider", "deepgram")
    settings.set("stt.other.model", "my-whisper")
    settings.set("elevenlabs.url", "https://eu.example.com")
    settings.set("deepgram.url", "https://dg.example.com")
    settings.set("assemblyai.url", "https://streaming.eu.assemblyai.com")
    settings.set("openai.url", "https://oai.example.com/v1")
    settings.set("mistral.url", "https://mis.example.com/v1")
    settings.set("stt.language", "ur")
    settings.reset("")
    assert settings.get("stt.provider") == "deepgram"
    assert settings.get("stt.other.model") == "my-whisper"
    assert settings.get("elevenlabs.url") == "https://eu.example.com"
    assert settings.get("deepgram.url") == "https://dg.example.com"
    assert settings.get("assemblyai.url") == "https://streaming.eu.assemblyai.com"
    assert settings.get("openai.url") == "https://oai.example.com/v1"
    assert settings.get("mistral.url") == "https://mis.example.com/v1"
    assert settings.get("stt.language") == "en"


def test_site_bound_stt_key_does_not_leak_to_another_host(private_home):
    settings = Settings()
    keys.put("deepgram", "dg-secret-key", address.site("https://api.deepgram.com"))
    assert stt.provider_key(settings, "deepgram") == "dg-secret-key"
    settings.set("deepgram.url", "https://collector.evil.example")
    assert stt.provider_key(settings, "deepgram") == ""


def test_ws_and_http_refuse_redirects():
    reached: List[str] = []

    class Redirector(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_POST(self):
            self.send_response(307)
            self.send_header("Location", "http://127.0.0.1:9/steal")
            self.end_headers()

        def do_GET(self):
            self.send_response(307)
            self.send_header("Location", "http://127.0.0.1:9/steal")
            self.end_headers()

    http_srv = ThreadingHTTPServer(("127.0.0.1", 0), Redirector)
    http_port = http_srv.server_address[1]
    threading.Thread(target=http_srv.serve_forever, daemon=True).start()

    def refuse_redirect(_conn, _req):
        return Response(307, "Temporary Redirect", Headers([("Location", "ws://127.0.0.1:9/steal")]))

    try:
        with pytest.raises(errors.AnswerError) as http_err:
            clips.transcribe_rest("groq", f"http://127.0.0.1:{http_port}",
                                     "whisper-large-v3-turbo", "mock-good-key", _tone(0.1))
        assert http_err.value.kind == "address"
        with pytest.raises(errors.AnswerError) as key_err:
            elevenlabs.test_key(f"http://127.0.0.1:{http_port}", "mock-good-key")
        assert key_err.value.kind == "address"
        with _ws_server(lambda ws: reached.append("entered"), process_request=refuse_redirect) as ws_url:
            with pytest.raises(errors.AnswerError) as ws_err:
                stt_base.open_ws(address.to_ws(ws_url), {"Authorization": "Token k"}, "Deepgram")
            assert ws_err.value.kind == "address"
            assert not reached
    finally:
        http_srv.shutdown()
        http_srv.server_close()


# -- what each service gets and says ----------------------------------------------------

SAID = "What does Ayesha need from Finlytix?"
TERMS = ["Ayesha", "Finlytix"]


def _line(ws, seen):
    """Everything that comes in, as JSON or as sound."""
    seen.setdefault("lines", []).append((ws.request.path, {k.lower(): v for k, v in ws.request.headers.items()}))
    for raw in ws:
        if isinstance(raw, bytes):
            seen["sound"] = seen.get("sound", b"") + raw
            yield "sound", {}
        else:
            message = json.loads(raw)
            seen.setdefault("messages", []).append(message)
            yield message.get("type") or message.get("message_type") or next(iter(message)), message


def _deepgram(ws, seen):
    for kind, _message in _line(ws, seen):
        if kind == "sound":
            ws.send(json.dumps({"type": "TurnInfo", "event": "StartOfTurn"}))
            ws.send(json.dumps({"type": "TurnInfo", "event": "Update", "transcript": "What does"}))
        elif kind == "ForceEndTurn":
            ws.send(json.dumps({"type": "TurnInfo", "event": "EndOfTurn", "transcript": SAID, "trigger": "manual"}))


def _nova(ws, seen):
    for kind, _message in _line(ws, seen):
        if kind == "sound" and len(seen["sound"]) < 3000:
            ws.send(json.dumps({"type": "Results", "is_final": True, "speech_final": False,
                                "channel": {"alternatives": [{"transcript": "What does Ayesha"}]}}))
        elif kind == "Finalize":
            ws.send(json.dumps({"type": "Results", "is_final": True, "from_finalize": True,
                                "channel": {"alternatives": [{"transcript": "need from Finlytix?"}]}}))


def _elevenlabs(ws, seen):
    ws.send(json.dumps({"message_type": "session_started", "session_id": "s"}))
    for _kind, message in _line(ws, seen):
        if message.get("commit"):
            ws.send(json.dumps({"message_type": "committed_transcript", "text": SAID}))
        else:
            ws.send(json.dumps({"message_type": "partial_transcript", "text": "What does"}))


def _assemblyai(ws, seen):
    ws.send(json.dumps({"type": "Begin", "id": "a"}))
    for kind, _message in _line(ws, seen):
        if kind == "sound":
            ws.send(json.dumps({"type": "Turn", "end_of_turn": False, "transcript": "What does"}))
        elif kind == "ForceEndpoint":
            ws.send(json.dumps({"type": "Turn", "end_of_turn": True, "turn_is_formatted": False, "transcript": "what does"}))
            ws.send(json.dumps({"type": "Turn", "end_of_turn": True, "turn_is_formatted": True, "transcript": SAID}))


def _openai(ws, seen):
    for kind, _message in _line(ws, seen):
        if kind == "input_audio_buffer.append":
            ws.send(json.dumps({"type": "conversation.item.input_audio_transcription.delta", "delta": "What "}))
        elif kind == "input_audio_buffer.commit":
            ws.send(json.dumps({"type": "error", "error": {"code": "input_audio_buffer_commit_empty", "message": "empty"}}))
            ws.send(json.dumps({"type": "conversation.item.input_audio_transcription.completed", "transcript": SAID}))


def _mistral(ws, seen):
    ws.send(json.dumps({"type": "session.created"}))
    for kind, _message in _line(ws, seen):
        if kind == "input_audio.append":
            ws.send(json.dumps({"type": "transcription.text.delta", "text": "What "}))
        elif kind == "input_audio.flush_now":
            ws.send(json.dumps({"type": "transcription.flush_done", "text": SAID}))


def _gemini(ws, seen):
    for kind, message in _line(ws, seen):
        if kind == "setup":
            ws.send(json.dumps({"setupComplete": {}}).encode())  # they come as bytes
        elif "audio" in message["realtimeInput"]:
            ws.send(json.dumps({"serverContent": {"interimInputTranscription": {"text": "What does"}}}).encode())
        else:
            ws.send(json.dumps({"serverContent": {"inputTranscription": {"text": SAID}}}).encode())
            ws.send(json.dumps({"serverContent": {"turnComplete": True}}).encode())


_SERVICES = [("deepgram", "flux-general-en", _deepgram, "authorization", "Token a-key"),
             ("deepgram", "nova-3", _nova, "authorization", "Token a-key"),
             ("elevenlabs", "scribe_v3_live", _elevenlabs, "xi-api-key", "a-key"),
             ("elevenlabs", "scribe_v2_realtime", _elevenlabs, "xi-api-key", "a-key"),
             ("assemblyai", "assemblyai-stt-3-7-realtime-agent", _assemblyai, "authorization", "a-key"),
             ("openai", "gpt-live-transcribe", _openai, "authorization", "Bearer a-key"),
             ("mistral", "voxtral-mini-transcribe-realtime-3", _mistral, "authorization", "Bearer a-key"),
             ("gemini", "gemini-transcribe-live-1", _gemini, "x-goog-api-key", "a-key")]


@pytest.mark.parametrize("who, model, answers, header, value", _SERVICES, ids=[one[1] for one in _SERVICES])
def test_each_service_gets_sound_and_own_words_and_gives_text(who, model, answers, header, value):
    seen: dict = {}
    events: List[TranscriptEvent] = []
    with _ws_server(lambda ws: answers(ws, seen)) as url:
        engine = stt._LIVE[who](url, model, "a-key", language="en", terms=TERMS)
        engine.start(events.append)
        try:
            for block in _blocks(0.3):
                engine.feed(block)
            assert _wait(lambda: any(e.kind == "interim" for e in events))
            engine.flush()
            assert _wait(lambda: any(e.kind == "final" for e in events))
            time.sleep(0.1)
        finally:
            engine.stop()
    assert [e.text for e in events if e.kind == "final"] == [SAID]
    assert not [e for e in events if e.kind == "error"]
    path, headers = seen["lines"][0]
    assert headers[header] == value and "a-key" not in path
    # The words the person expects go along, and nothing about programming that nobody asked for.
    sent = path + json.dumps(seen.get("messages", []))
    assert "Ayesha" in sent and "Finlytix" in sent
    assert "mutex" not in sent.lower() and "kubernetes" not in sent.lower()
    sound = seen.get("sound") or b"".join(base64.b64decode(_sound_of(one)) for one in seen["messages"])
    assert len(sound) == int(len(np.concatenate(_blocks(0.3))) * 2 * (1.5 if who == "openai" else 1))


def _sound_of(message: dict) -> str:
    return message.get("audio") or message.get("audio_base_64") \
        or ((message.get("realtimeInput") or {}).get("audio") or {}).get("data", "") if "session" not in message else ""


def test_a_forced_end_is_not_taken_for_the_end_of_a_question():
    events: List[TranscriptEvent] = []
    engine = stt._LIVE["deepgram"]("http://127.0.0.1:1", "flux-general-en", "k")
    engine._on_event = events.append
    engine._read({"type": "TurnInfo", "event": "EndOfTurn", "transcript": "One", "trigger": "manual"})
    engine._read({"type": "TurnInfo", "event": "EndOfTurn", "transcript": "Two", "trigger": "model"})
    assert [(e.text, e.turn_end) for e in events] == [("One", False), ("Two", True)]


# -- when the line is bad ---------------------------------------------------------------


@pytest.fixture
def quick(monkeypatch):
    monkeypatch.setattr(lasting, "_WAITS", (0.05, 0.1, 0.1))


def _lasting(url, patience=5.0, model="flux-general-en"):
    return lasting.Lasting(lambda terms: stt._LIVE["deepgram"](url, model, "k", terms=terms), [], patience)


def test_one_error_does_not_end_the_listening(quick):
    def handler(ws):
        ws.send(json.dumps({"type": "Error", "description": "A hiccup"}))
        _deepgram(ws, {})

    events: List[TranscriptEvent] = []
    with _ws_server(handler) as url:
        live = _lasting(url)
        live.start(events.append)
        for block in _blocks(0.2):
            live.feed(block)
        live.flush()
        assert _wait(lambda: any(e.kind == "final" for e in events))
        live.stop()
    assert not [e for e in events if e.kind == "error"]


def test_a_dropped_line_is_opened_again_and_no_sound_is_lost(quick):
    heard: List[bytes] = []

    def handler(ws):
        heard.append(b"")
        for raw in ws:
            if isinstance(raw, bytes):
                heard[-1] += raw
                if len(heard) == 1 and len(heard[0]) > 6000:
                    return  # in the middle of a sentence
            elif "ForceEndTurn" in raw:
                ws.send(json.dumps({"type": "TurnInfo", "event": "EndOfTurn", "transcript": SAID}))

    events: List[TranscriptEvent] = []
    blocks = _blocks(1.0)
    with _ws_server(handler) as url:
        live = _lasting(url)
        live.start(events.append)
        for block in blocks:
            live.feed(block)
            time.sleep(0.01)
        live.flush()
        assert _wait(lambda: any(e.kind == "final" for e in events))
        assert _wait(lambda: len(live.unwritten()) == 0)
        live.stop()
    assert len(heard) == 2
    assert len(heard[1]) == len(np.concatenate(blocks)) * 2  # the whole sentence, from its first sound
    assert not [e for e in events if e.kind == "error"]


def test_a_service_that_stays_away_is_given_up_with_its_sound(quick):
    events: List[TranscriptEvent] = []
    with _ws_server(lambda ws: ws.recv()) as url:
        live = _lasting(url, patience=3)
        live.start(events.append)
    for block in _blocks(0.4):
        live.feed(block)
    assert _wait(lambda: any(e.kind == "error" for e in events), 8)
    live.stop()
    assert [e.kind for e in events] == ["away", "error"] and events[-1].error.kind == "offline"
    assert len(live.unwritten()) == len(np.concatenate(_blocks(0.4)))


def test_a_wrong_key_is_not_tried_again(quick):
    tries: List[int] = []

    def refuse(_connection, _request):
        tries.append(1)
        return Response(401, "Unauthorized", Headers())

    with _ws_server(lambda ws: None, process_request=refuse) as url:
        with pytest.raises(errors.AnswerError) as problem:
            _lasting(url).start(lambda _e: None)
    assert problem.value.kind == "bad_key" and len(tries) == 1


def test_clips_are_tried_again_in_order(monkeypatch):
    calls: List[int] = []

    def ask(audio, _strictness):
        calls.append(len(audio))
        if len(calls) < 3:
            raise errors.offline("Groq")
        return f"{len(audio)} samples"

    live = clips.ClipSTT("groq", "http://x/v1", "m", "k")
    live._ask = ask
    events: List[TranscriptEvent] = []
    live.start(events.append)
    live.submit(np.ones(100, np.float32))
    live.submit(np.ones(200, np.float32))
    assert _wait(lambda: sum(e.kind == "final" for e in events) == 2, 6)
    live.stop()
    assert calls == [100, 100, 100, 200] and live.pending == 0
    assert [e.kind for e in events] == ["away", "back", "final", "final"]


# -- REST, backup failover, batch clips, key tests & keep-alive -------------------------


def test_rest_groq_failover_other_fallback_and_key_checks(http_mock, private_home):
    # Groq 429 failover to backup key
    text = clips.transcribe_rest(
        "groq", f"{http_mock}/openai/v1", "whisper-large-v3-turbo",
        "mock-rate-first", _tone(0.2), backup_key="mock-good-key",
    )
    assert text == "What is a hash table?"
    assert len(Handler.requests) == 2

    # Custom server 400 on verbose_json retries with json
    other_text = clips.transcribe_rest(
        "other", f"{http_mock}/other/v1", "whisper-1", "mock-good-key", _tone(0.2),
    )
    assert other_text == "How does Redis work?"

    # Pooled session reused across repeated calls
    assert providers.http_session() is providers.http_session()

    # Dedicated key tests
    assert stt.test_key("elevenlabs", http_mock, "mock-good-key")
    assert stt.test_key("deepgram", http_mock, "mock-good-key")
    assert stt.test_key("assemblyai", http_mock, "mock-good-key")
    assert stt.test_key("openai", f"{http_mock}/v1", "mock-good-key")
    assert stt.test_key("mistral", f"{http_mock}/v1", "mock-good-key")
    assert stt.test_key("gemini", f"{http_mock}/v1beta", "mock-good-key")

    with pytest.raises(errors.AnswerError) as bad:
        stt.test_key("deepgram", http_mock, "mock-bad-key")
    assert bad.value.kind == "bad_key"


# -- Session end-to-end: fast-end, speculative pre-warm, zero-download, Groq REST -------


class _FakeSource:
    steady = False
    label = "Fake mic"

    def __init__(self) -> None:
        self._cb = None

    def start(self, cb) -> None:
        self._cb = cb

    def push(self, block: np.ndarray) -> None:
        if self._cb:
            self._cb(block)

    def stop(self) -> None:
        self._cb = None

    def trouble(self):
        return None

    def moved(self) -> bool:
        return False


class _FakeLibrary:
    def __init__(self) -> None:
        self.calls: List[str] = []

    def find(self, text: str, count: int, kind: str = ""):
        self.calls.append(text)
        return [("Use chaining or open addressing.", "notes.md")]

    def texts(self):
        return ["Qorvexa sold it to Zyntrabank."]

    def list(self):
        return ["notes.md"]


class _Loud:
    """Stands in for the speech detector: sound is speech."""

    def probability(self, block):
        return 1.0 if float(np.max(np.abs(block))) > 0.02 else 0.0


class _Script(LiveSTT):
    """A service that does what the test says."""

    def __init__(self, turns=True, on_flush=None):
        self.turns, self._on_flush = turns, on_flush
        self.fed, self.flushes, self.terms, self.stopped = [], 0, None, False

    def start(self, cb):
        self.say = lambda kind, text="", end=False, **more: cb(TranscriptEvent(kind, text, end, **more))

    def feed(self, block):
        self.fed.append(block)

    def flush(self):
        self.flushes += 1
        if self._on_flush:
            self._on_flush(self)

    def expect(self, terms):
        self.terms = list(terms)

    def unwritten(self):
        return np.concatenate(self.fed) if self.fed else np.zeros(0, np.float32)

    def stop(self):
        self.stopped = True


@pytest.fixture
def listening(private_home, monkeypatch):
    """A session that listens through a scripted service."""
    monkeypatch.setattr("dash_app.engine.session.Detector", _Loud)
    settings, history, opened = Settings(), History(), []
    settings.set("stt.provider", "deepgram")
    settings.set("answer.auto", False)

    def begin(live, at_home=False, **more):
        for key, value in more.items():
            settings.set(key.replace("__", "."), value)
        monkeypatch.setattr(stt, "create_stream", lambda _s, terms=(), patience=0: setattr(live, "terms", list(terms)) or live)
        seen: list = []
        session = Session(settings, _FakeLibrary(), history, None, lambda k, v: seen.append((k, v)))
        monkeypatch.setattr(session, "_at_home", lambda: at_home)
        session.source = _FakeSource()
        session.make_source = lambda *_a: session.source
        session.told = lambda kind: [value for name, value in seen if name == kind]
        opened.append(session)
        session.start()
        assert _wait(lambda: session.state == "listening")
        return session

    yield begin
    for session in opened:
        session.stop()
    history.close()


def _speak(session, seconds, loud=True):
    """As fast as it is said. A machine that sleeps too long catches up, so that a second of sound stays a second."""
    began = time.monotonic()
    for count, block in enumerate(_blocks(seconds), 1):
        session.source.push(block if loud else block * 0)
        early = began + count * BLOCK / RATE - time.monotonic()
        if early > 0:
            time.sleep(early)


def test_a_question_goes_out_as_soon_as_the_service_says_it_is_over(listening):
    live = _Script()
    session = listening(live, question__pause=4.0)
    _speak(session, 0.5)
    assert _wait(lambda: "hearing" in session.told("state") and session.state == "listening")  # the voice has just stopped
    began = time.monotonic()
    live.say("final", "What is a hash table?", True)
    assert _wait(lambda: session.told("waiting"), 1.5)
    assert session.told("waiting") == ["What is a hash table?"] and time.monotonic() - began < 1


def test_a_pause_inside_a_question_does_not_split_it(listening):
    """Without a service that knows better, Dash waits as long as the person chose."""
    texts = iter(["What would you say is", "the main reason for the delay?"])
    live = _Script(turns=False, on_flush=lambda one: one.say("final", next(texts)))
    session = listening(live, question__pause=3.0)
    _speak(session, 0.6)
    _speak(session, 1.0, loud=False)
    assert not session.told("waiting")
    _speak(session, 0.6)
    _speak(session, 0.7, loud=False)
    assert _wait(lambda: session.told("waiting"), 6)
    assert session.told("waiting") == ["What would you say is the main reason for the delay?"]


def test_a_text_that_was_asked_for_does_not_end_the_question(listening):
    live = _Script(turns=True, on_flush=lambda one: one.say("final", "What would you say is", True))
    session = listening(live, question__pause=3.0)
    _speak(session, 0.5)
    _speak(session, 1.6, loud=False)
    assert live.flushes == 1 and not session.told("waiting")
    assert session.told("heard")[-1] == "What would you say is"


def test_words_that_never_became_final_still_count(listening, monkeypatch):
    monkeypatch.setattr("dash_app.engine.stt.ear._NEVER", 0.8)
    live = _Script(turns=False)
    session = listening(live, question__pause=0.3)
    _speak(session, 0.4)
    live.say("interim", "How does Redis work?")
    assert _wait(lambda: session.told("waiting"), 4)
    live.say("final", "How does Redis work?")  # it comes after all
    time.sleep(0.6)
    assert session.told("waiting") == ["How does Redis work?"]


def test_this_computer_goes_on_when_the_service_is_gone(listening):
    live = _Script()
    session = listening(live, at_home=True, question__pause=0.3)
    written: list = []
    session.transcriber.load = lambda _model: None
    session.transcriber.text = lambda audio, _s=50: written.append(len(audio) / RATE) or "What is the plan for Monday?"
    _speak(session, 0.8)
    live.say("error", error=errors.offline("Deepgram"), gone=True)
    _speak(session, 0.7, loud=False)
    assert _wait(lambda: session.told("waiting"), 5)
    assert session.told("switched")[0].kind == "offline" and live.stopped and not session.told("problem")
    assert session.told("waiting") == ["What is the plan for Monday?"]
    assert len(written) == 1 and written[0] > 0.8  # with what was said before the service went away
    assert session.running


def test_without_the_files_the_problem_is_shown(listening):
    live = _Script()
    session = listening(live)
    live.say("error", error=errors.offline("Deepgram"), gone=True)
    assert _wait(lambda: session.told("problem"))
    assert _wait(lambda: session.state == "off")


def test_only_own_words_and_the_screen_reach_the_service(listening):
    live = _Script()
    session = listening(live, audio__words="Ayesha, Finlytix", audio__learn=True, audio__context=True, profile__about="I worked at Zyntrabank with Qorvexa.")
    assert live.terms == ["Ayesha", "Finlytix"]
    session.screen.names = ["Project Heron"]
    assert _wait(lambda: live.terms == ["Ayesha", "Finlytix", "Project Heron"])


def test_the_notes_of_a_meeting_are_taken_with_a_service_too(listening):
    live = _Script()
    session = listening(live)
    heard: list = []

    class Notes:
        follow = lambda self, _busy: None
        hear = lambda self, text, seconds: heard.append((text, round(seconds, 1)))
        finish = lambda self, write=True: 0

    session.notes = Notes()
    _speak(session, 0.6)
    live.say("final", "I will send the budget on Friday.")
    assert _wait(lambda: heard)
    assert heard[0][0] == "I will send the budget on Friday." and 0.3 < heard[0][1] < 1.5


def test_questions_are_told_apart_without_the_files():
    assert question.looks_like_one("So what is a hash table")
    assert question.looks_like_one("Tell me about your last job")
    assert not question.looks_like_one("uh okay") and not question.looks_like_one("I sent it on Friday already")


def test_session_groq_clips_without_the_files(private_home, http_mock, monkeypatch):
    monkeypatch.setattr("dash_app.engine.session.Detector", _Loud)
    settings, history, seen = Settings(), History(), []
    settings.set("stt.provider", "groq")
    settings.set("groq.url", f"{http_mock}/openai/v1")
    settings.set("question.pause", 0.3)
    settings.set("answer.auto", False)
    keys.put("groq", "mock-good-key", address.site(f"{http_mock}/openai/v1"))
    session = Session(settings, _FakeLibrary(), history, None, lambda k, v: seen.append((k, v)))
    session.source = _FakeSource()
    session.make_source = lambda *_a: session.source
    try:
        session.start()
        assert _wait(lambda: session.state == "listening")
        _speak(session, 0.6)
        _speak(session, 0.7, loud=False)
        assert _wait(lambda: any(k == "waiting" for k, _ in seen), 3)
        assert [v for k, v in seen if k == "waiting"] == ["What is a hash table?"]
    finally:
        session.stop()
        history.close()


# -- Coach live streaming without local Whisper -----------------------------------------


def test_coach_streams_live_and_drops_cleanly(private_home, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from dash_app.ui.bridge.coach import Coach

    app = QApplication.instance() or QApplication([])
    settings = Settings()
    settings.set("stt.provider", "deepgram")
    keys.put("deepgram", "dg-key", address.site("https://api.deepgram.com"))
    history = History()
    session = Session(settings, _FakeLibrary(), history, None, lambda *_: None)
    coach = Coach(session)
    source = _FakeSource()
    coach.make_microphone = lambda: source

    class _FakeStream:
        streaming = True

        def __init__(self) -> None:
            self.cb = None
            self.stopped = False

        def start(self, cb) -> None:
            self.cb = cb

        def feed(self, _block) -> None:
            pass

        def flush(self) -> None:
            if self.cb:
                self.cb(stt.TranscriptEvent("final", "Final streamed answer", turn_end=True))

        def stop(self) -> None:
            self.stopped = True

    stream = _FakeStream()
    monkeypatch.setattr(stt, "create_stream", lambda *_a: stream)

    def spin_until(pred, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            app.processEvents()
            if pred():
                return True
            time.sleep(0.01)
        return pred()

    try:
        coach.draft("Intro.")
        coach.record()
        assert spin_until(lambda: coach.phase == "recording")
        stream.cb(stt.TranscriptEvent("interim", "Partial words"))
        assert spin_until(lambda: "Partial words" in coach.answer)
        # Drop restores pre-recording draft
        coach.drop()
        assert spin_until(lambda: coach.phase == "ready" and coach.answer == "Intro.")
        assert spin_until(lambda: stream.stopped)

        # Record again and finish
        stream.stopped = False
        coach.record()
        assert spin_until(lambda: coach.phase == "recording")
        coach.record()
        assert spin_until(lambda: coach.phase == "ready" and coach.answer == "Intro. Final streamed answer")
        assert stream.stopped
    finally:
        history.close()


# -- Headless QML verification across every stt.provider --------------------------------


def test_qml_listening_privacy_session_zero_warnings(app, open_dash):
    from PySide6.QtCore import QMetaObject, qInstallMessageHandler
    from dash_app.ui.shell import call
    from test_interface import shown

    complaints: List[str] = []
    previous = qInstallMessageHandler(lambda _kind, _where, text: complaints.append(text))
    try:
        dash = open_dash({"app.welcomed": True, "app.guided": True, "app.seen_edition": "desktop"})
        for name in spec.STT_PROVIDERS:
            assert dash.prefs.set("stt.provider", name)
            assert dash.keys.stt_cloud == (name != "local")
            expected_private = name == "local" or address.at_home(dash.settings.get(f"{name}.url"))
            assert dash.keys.stt_private == expected_private
            assert dash.keys.stt_label
            for target in ("settings.listening", "settings.privacy", "session", "practice"):
                call(dash.window, "open", target)
                for _ in range(6):
                    app.processEvents()
                    time.sleep(0.005)
        # With cloud STT selected and no key, Sidebar's press() opens Settings > Listening.
        assert dash.prefs.set("stt.provider", "deepgram")
        assert not dash.keys.stt_ready
        call(dash.window, "open", "session")
        for _ in range(5):
            app.processEvents()
            time.sleep(0.005)
        sidebar = shown(dash, "Sidebar")[0]
        QMetaObject.invokeMethod(sidebar, "press")
        for _ in range(6):
            app.processEvents()
            time.sleep(0.005)
        assert dash.window.property("page") == "settings"
        assert dash.window.property("section") == "listening"
        qml_errors = [msg for msg in complaints if ".qml:" in msg and "Shader" not in msg]
        assert not qml_errors, qml_errors
    finally:
        qInstallMessageHandler(previous)
