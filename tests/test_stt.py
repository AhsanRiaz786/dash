"""End-to-end tests for multi-provider cloud and streaming speech-to-text."""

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
from dash_app.engine.session import Session, _heuristic_classify
from dash_app.engine.sound import BLOCK, RATE
from dash_app.engine.stt import (assemblyai, base as stt_base, deepgram, elevenlabs, gemini,
                                 groq_stt, mistral, openai_stt)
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
        ("gsk_abcdef1234567890", "gsk_abcdef[hidden]"),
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
            groq_stt.transcribe_rest("groq", f"http://127.0.0.1:{http_port}",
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


# -- WebSocket protocol tests for all 6 streaming providers -----------------------------


def test_elevenlabs_ws_streaming_and_session_resume():
    seen = {"headers": [], "paths": [], "commits": 0, "dropped": False}

    def handler(ws):
        seen["headers"].append(dict(ws.request.headers))
        seen["paths"].append(ws.request.path)
        if not seen["dropped"]:
            ws.send(json.dumps({
                "message_type": "session_started",
                "session_id": "sess-1",
                "resume_token": "tok-1",
                "last_segment_index": 0,
            }))
            _ = ws.recv()
            ws.send(json.dumps({"message_type": "partial_transcript", "text": "What is"}))
            ws.send(json.dumps({"message_type": "eager_end_of_turn", "text": "What is a mutex?"}))
            ws.send(json.dumps({"message_type": "turn_resumed"}))
            seen["dropped"] = True
            ws.close()
            return
        ws.send(json.dumps({
            "message_type": "session_resumed",
            "session_id": "sess-1",
            "resume_token": "tok-2",
            "last_segment_index": 0,
        }))
        for raw in ws:
            msg = json.loads(raw)
            if msg.get("commit"):
                seen["commits"] += 1
                ws.send(json.dumps({
                    "message_type": "committed_transcript",
                    "segment_index": 1,
                    "text": "What is a mutex?",
                }))
                return

    events: List[stt.TranscriptEvent] = []
    with _ws_server(handler) as url:
        engine = elevenlabs.ElevenLabsSTT(url, "scribe_v3_live", "el-test-key", eager=True)
        engine.start(events.append)
        try:
            for block in _blocks(0.15):
                engine.feed(block)
            assert _wait(lambda: any(e.kind == "resumed" for e in events))
            assert _wait(lambda: len(seen["headers"]) >= 2)
            engine.flush()
            assert _wait(lambda: any(e.kind == "final" and e.turn_end for e in events))
        finally:
            engine.stop()

    assert seen["headers"][0].get("xi-api-key") == "el-test-key"
    assert "el-test-key" not in seen["paths"][0]
    assert seen["headers"][1].get("xi-session-id") == "sess-1"
    assert seen["headers"][1].get("xi-resume-token") == "tok-1"
    assert seen["headers"][1].get("xi-resume-last-segment-index") == "0"
    assert any(e.kind == "interim" for e in events)
    assert any(e.kind == "eager" for e in events)
    assert any(e.kind == "final" and e.text == "What is a mutex?" for e in events)


def test_gemini_ws_header_auth_hybrid_vad_and_modes():
    seen = {"headers": [], "paths": [], "setups": [], "audio_end": 0}

    def handler(ws):
        seen["headers"].append(dict(ws.request.headers))
        seen["paths"].append(ws.request.path)
        setup = json.loads(ws.recv())
        seen["setups"].append(setup)
        ws.send(json.dumps({"setupComplete": {}}))
        for raw in ws:
            msg = json.loads(raw)
            if msg.get("realtimeInput", {}).get("audioStreamEnd"):
                seen["audio_end"] += 1
                ws.send(json.dumps({
                    "serverContent": {
                        "inputTranscription": {"text": "Explain hash tables", "finished": True},
                        "turnComplete": True,
                    }
                }))
                return
            if msg.get("realtimeInput", {}).get("audio"):
                ws.send(json.dumps({
                    "serverContent": {
                        "inputTranscription": {"text": "Explain hash", "finished": False},
                    }
                }))

    for smart, expected_mode in ((True, "SMART"), (False, "VERBATIM")):
        events: List[stt.TranscriptEvent] = []
        with _ws_server(handler) as url:
            engine = gemini.GeminiSTT(url, "gemini-transcribe-live-1", "gem-secret-key", smart=smart)
            engine.start(events.append)
            try:
                for block in _blocks(0.15):
                    engine.feed(block)
                assert _wait(lambda: any(e.kind == "interim" for e in events))
                engine.flush()
                assert _wait(lambda: any(e.kind == "final" and e.turn_end for e in events))
            finally:
                engine.stop()
        assert seen["setups"][-1]["setup"]["inputAudioTranscription"]["mode"] == expected_mode
        assert seen["headers"][-1].get("x-goog-api-key") == "gem-secret-key"
        assert "key=" not in seen["paths"][-1]
    assert seen["audio_end"] == 2


def test_deepgram_flux_and_nova3_binary_protocols():
    flux_seen = {"auth": "", "path": "", "binary": 0, "closed": False}

    def flux_handler(ws):
        flux_seen["auth"] = ws.request.headers.get("Authorization", "")
        flux_seen["path"] = ws.request.path
        for frame in ws:
            if isinstance(frame, bytes):
                flux_seen["binary"] += 1
                ws.send(json.dumps({"type": "TurnInfo", "event": "StartOfTurn"}))
                ws.send(json.dumps({"type": "TurnInfo", "event": "Update", "transcript": "How does"}))
                ws.send(json.dumps({"type": "TurnInfo", "event": "EagerEndOfTurn", "transcript": "How does Redis work?"}))
                ws.send(json.dumps({"type": "TurnInfo", "event": "TurnResumed"}))
            else:
                msg = json.loads(frame)
                if msg.get("type") == "ForceEndTurn":
                    ws.send(json.dumps({"type": "TurnInfo", "event": "EndOfTurn", "transcript": "How does Redis work?"}))
                elif msg.get("type") == "CloseStream":
                    flux_seen["closed"] = True
                    return

    events: List[stt.TranscriptEvent] = []
    with _ws_server(flux_handler) as url:
        engine = deepgram.DeepgramSTT(url, "flux-general-en", "dg-key", eager=True)
        engine.start(events.append)
        try:
            for block in _blocks(0.2):
                engine.feed(block)
            assert _wait(lambda: any(e.kind == "eager" for e in events))
            engine.flush()
            assert _wait(lambda: any(e.kind == "final" and e.turn_end for e in events))
        finally:
            engine.stop()

    assert flux_seen["auth"] == "Token dg-key"
    assert flux_seen["path"].startswith("/v2/listen?")
    assert flux_seen["binary"] >= 1
    assert any(e.kind == "speech_start" for e in events)
    assert any(e.kind == "resumed" for e in events)
    assert any(e.kind == "final" and e.text == "How does Redis work?" for e in events)

    nova_seen = {"auth": "", "path": "", "binary": 0}

    def nova_handler(ws):
        nova_seen["auth"] = ws.request.headers.get("Authorization", "")
        nova_seen["path"] = ws.request.path
        for frame in ws:
            if isinstance(frame, bytes):
                nova_seen["binary"] += 1
                if nova_seen["binary"] == 1:
                    ws.send(json.dumps({"type": "SpeechStarted"}))
                    ws.send(json.dumps({
                        "type": "Results",
                        "is_final": True,
                        "speech_final": False,
                        "channel": {"alternatives": [{"transcript": "What is TCP?"}]},
                    }))
            else:
                msg = json.loads(frame)
                if msg.get("type") == "Finalize":
                    ws.send(json.dumps({"type": "UtteranceEnd"}))
                elif msg.get("type") == "CloseStream":
                    return

    nova_events: List[stt.TranscriptEvent] = []
    with _ws_server(nova_handler) as url:
        engine = deepgram.DeepgramSTT(url, "nova-3", "dg-key")
        engine.start(nova_events.append)
        try:
            for block in _blocks(0.2):
                engine.feed(block)
            assert _wait(lambda: any(e.kind == "speech_start" for e in nova_events))
            engine.flush()
            assert _wait(lambda: any(e.kind == "final" and e.turn_end for e in nova_events))
        finally:
            engine.stop()

    assert nova_seen["auth"] == "Token dg-key"
    assert nova_seen["path"].startswith("/v1/listen?")
    assert nova_seen["binary"] >= 1
    assert any(e.kind == "final" and e.text == "What is TCP?" for e in nova_events)


def test_assemblyai_raw_auth_binary_and_batch():
    seen = {"auth": "", "binary": 0, "forced": 0}

    def handler(ws):
        seen["auth"] = ws.request.headers.get("Authorization", "")
        ws.send(json.dumps({"type": "Begin", "id": "aai-1"}))
        for frame in ws:
            if isinstance(frame, bytes):
                seen["binary"] += 1
                ws.send(json.dumps({"type": "SpeechStarted"}))
                ws.send(json.dumps({"type": "Turn", "end_of_turn": False, "transcript": "Explain"}))
            else:
                msg = json.loads(frame)
                if msg.get("type") == "ForceEndpoint":
                    seen["forced"] += 1
                    ws.send(json.dumps({"type": "Turn", "end_of_turn": True, "transcript": "Explain closures"}))
                elif msg.get("type") == "Terminate":
                    return

    with _ws_server(handler) as url:
        text = assemblyai.transcribe_batch(url, "aai-raw-key", _tone(0.25))
    assert text == "Explain closures"
    assert seen["auth"] == "aai-raw-key"
    assert not seen["auth"].startswith("Bearer ")
    assert seen["binary"] >= 1 and seen["forced"] >= 1


def test_openai_ga_realtime_24k_and_no_beta_header():
    seen = {"headers": {}, "session": {}, "audio_bytes": 0}

    def handler(ws):
        seen["headers"] = dict(ws.request.headers)
        seen["session"] = json.loads(ws.recv())
        for raw in ws:
            msg = json.loads(raw)
            if msg.get("type") == "input_audio_buffer.append":
                seen["audio_bytes"] += len(base64.b64decode(msg["audio"]))
                ws.send(json.dumps({"type": "conversation.item.input_audio_transcription.delta", "delta": "Why "}))
            elif msg.get("type") == "input_audio_buffer.commit":
                ws.send(json.dumps({
                    "type": "conversation.item.input_audio_transcription.completed",
                    "transcript": "Why use an index?",
                }))
                return

    events: List[stt.TranscriptEvent] = []
    with _ws_server(handler) as url:
        engine = openai_stt.OpenAISTT(f"{url}/v1", "gpt-live-transcribe", "sk-test-key")
        engine.start(events.append)
        try:
            for block in _blocks(0.1):
                engine.feed(block)
            engine.flush()
            assert _wait(lambda: any(e.kind == "final" and e.turn_end for e in events))
        finally:
            engine.stop()

    assert seen["headers"].get("authorization") == "Bearer sk-test-key"
    assert "openai-beta" not in {k.lower() for k in seen["headers"]}
    assert seen["session"]["session"]["type"] == "transcription"
    assert seen["session"]["session"]["audio"]["input"]["format"]["rate"] == 24000
    assert seen["session"]["session"]["audio"]["input"]["turn_detection"] is None
    # 100 ms at 24 kHz int16 mono = 4800 bytes (1.5x of 16 kHz = 3200 bytes).
    expected_bytes = sum(len(stt_base.resample_16k_to_24k(b)) * 2 for b in _blocks(0.1))
    assert seen["audio_bytes"] == expected_bytes
    assert any(e.kind == "interim" for e in events)
    assert any(e.kind == "final" and e.text == "Why use an index?" for e in events)


def test_mistral_voxtral_session_created_and_flush_now():
    seen = {"update": {}, "flushed": False, "ended": False}

    def handler(ws):
        ws.send(json.dumps({"type": "session.created"}))
        seen["update"] = json.loads(ws.recv())
        for raw in ws:
            msg = json.loads(raw)
            if msg.get("type") == "input_audio.append":
                ws.send(json.dumps({"type": "transcription.text.delta", "text": "What is "}))
                ws.send(json.dumps({"type": "turn.eager_end", "text": "What is BFS?"}))
                ws.send(json.dumps({"type": "turn.resume"}))
            elif msg.get("type") == "input_audio.flush_now":
                seen["flushed"] = True
                ws.send(json.dumps({"type": "transcription.flush_done", "text": "What is BFS?"}))
            elif msg.get("type") == "input_audio.end":
                seen["ended"] = True
                return

    events: List[stt.TranscriptEvent] = []
    with _ws_server(handler) as url:
        engine = mistral.MistralSTT(f"{url}/v1", "voxtral-mini-transcribe-realtime-3", "mis-key")
        engine.start(events.append)
        try:
            for block in _blocks(0.15):
                engine.feed(block)
            assert _wait(lambda: any(e.kind == "resumed" for e in events))
            engine.flush()
            assert _wait(lambda: any(e.kind == "final" and e.turn_end for e in events))
        finally:
            engine.stop()

    assert seen["update"]["session"]["target_streaming_delay_ms"] == 240
    assert seen["flushed"]
    assert any(e.kind == "eager" for e in events)
    assert any(e.kind == "final" and e.text == "What is BFS?" for e in events)


# -- REST, backup failover, batch clips, key tests & keep-alive -------------------------


def test_rest_groq_failover_other_fallback_and_key_checks(http_mock, private_home):
    # Groq 429 failover to backup key
    text = groq_stt.transcribe_rest(
        "groq", f"{http_mock}/openai/v1", "whisper-large-v3-turbo",
        "mock-rate-first", _tone(0.2), backup_key="mock-good-key",
    )
    assert text == "What is a hash table?"
    assert len(Handler.requests) == 2

    # Custom server 400 on verbose_json retries with json
    other_text = groq_stt.transcribe_rest(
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

    # Batch clip helpers
    assert elevenlabs.transcribe_batch(http_mock, "mock-good-key", _tone(0.2)) == "What is a mutex?"
    assert deepgram.transcribe_batch(http_mock, "mock-good-key", _tone(0.2)) == "How do SQL indexes work?"
    assert gemini.transcribe_batch(f"{http_mock}/v1beta", "mock-good-key", _tone(0.2)) == "Tell me about your background."
    assert openai_stt.transcribe_batch(f"{http_mock}/v1", "mock-good-key", _tone(0.2)) == "Explain TCP and UDP."
    assert mistral.transcribe_batch(f"{http_mock}/v1", "mock-good-key", _tone(0.2)) == "Explain TCP and UDP."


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

    def list(self):
        return ["notes.md"]


def test_session_streaming_fast_end_prewarm_and_zero_download(private_home, monkeypatch):
    assert _heuristic_classify("What is a hash table?")[0] != "noise"
    assert _heuristic_classify("uh okay")[0] == "noise"

    settings = Settings()
    settings.set("stt.provider", "deepgram")
    settings.set("stt.fast_end", True)
    settings.set("stt.eager", True)
    settings.set("question.pause", 4.0)  # prove fast-end does NOT wait 4 seconds
    settings.set("answer.auto", True)
    settings.set("documents.use", True)
    keys.put("deepgram", "dg-key", address.site("https://api.deepgram.com"))

    history = History()
    library = _FakeLibrary()
    seen = []
    source = _FakeSource()

    class _FakeStream:
        streaming = True

        def __init__(self) -> None:
            self.cb = None

        def start(self, cb) -> None:
            self.cb = cb

        def feed(self, block) -> None:
            pass

        def flush(self) -> None:
            pass

        def stop(self) -> None:
            pass

    fake_stream = _FakeStream()
    monkeypatch.setattr(stt, "create_stream", lambda _s: fake_stream)
    monkeypatch.setattr(Session, "_make_segmenter", lambda self, quiet_seconds=0.6: None)

    session = Session(settings, library, history, None, lambda k, v: seen.append((k, v)))
    session.make_source = lambda *_a: source
    monkeypatch.setattr(session.answerer, "ask", lambda build, *_a: build(False) and (_ for _ in ()).throw(errors.empty("Mock")))

    try:
        session.start()
        assert _wait(lambda: session.state == "listening")
        # 1. Speculative pre-warm invalidated by turn_resumed
        fake_stream.cb(stt.TranscriptEvent("eager", "What is a queue?"))
        assert _wait(lambda: len(library.calls) == 1)
        fake_stream.cb(stt.TranscriptEvent("resumed"))
        time.sleep(0.05)

        # 2. Eager pre-warm hit consumed by instant turn_end final without re-querying Library
        fake_stream.cb(stt.TranscriptEvent("eager", "What is a hash table?"))
        assert _wait(lambda: len(library.calls) == 2)
        t0 = time.monotonic()
        fake_stream.cb(stt.TranscriptEvent("final", "What is a hash table?", turn_end=True))
        assert _wait(lambda: any(k == "asked" for k, _ in seen), timeout=1.5)
        assert time.monotonic() - t0 < 1.5
        assert _wait(lambda: any(k == "failed" for k, _ in seen), timeout=1.5)
        assert len(library.calls) == 2

        # 3. With stt.eager disabled, eager events do not trigger speculative lookups
        settings.set("stt.eager", False)
        fake_stream.cb(stt.TranscriptEvent("eager", "How does TCP work?"))
        time.sleep(0.1)
        assert len(library.calls) == 2
    finally:
        session.stop()
        history.close()


def test_session_groq_rest_loop_without_whisper(private_home, http_mock, monkeypatch):
    settings = Settings()
    settings.set("stt.provider", "groq")
    settings.set("groq.url", f"{http_mock}/openai/v1")
    settings.set("question.pause", 0.05)
    settings.set("answer.auto", False)
    keys.put("groq", "mock-good-key", address.site(f"{http_mock}/openai/v1"))

    history = History()
    library = _FakeLibrary()
    seen = []
    source = _FakeSource()

    class _FakeSeg:
        speaking = False

        def __init__(self, _d, _s, quiet_seconds=0.6) -> None:
            self.quiet_seconds = quiet_seconds
            self._emitted = False

        def set_sensitivity(self, _v) -> None:
            pass

        def feed(self, block):
            if float(np.max(np.abs(block))) > 0.05 and not self._emitted:
                self._emitted = True
                return _tone(0.2)
            return None

    monkeypatch.setattr("dash_app.engine.session.Detector", lambda: object())
    monkeypatch.setattr("dash_app.engine.session.Segmenter", _FakeSeg)
    session = Session(settings, library, history, None, lambda k, v: seen.append((k, v)))
    session.make_source = lambda *_a: source
    try:
        session.start()
        assert _wait(lambda: session.state == "listening")
        source.push(_tone(0.05))
        assert _wait(lambda: any(k == "waiting" for k, _ in seen), timeout=3.0)
        assert any(k == "heard" and "hash table" in v.lower() for k, v in seen)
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
    monkeypatch.setattr(stt, "create_stream", lambda _s: stream)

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
