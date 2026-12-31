"""Shared types, audio helpers, and safe WebSocket setup for speech-to-text."""

from __future__ import annotations

import contextlib
import io
import json
import queue
import re
import threading
import time
import wave
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple
from urllib.parse import urlsplit, urlunsplit

import numpy as np
import requests
from websockets.exceptions import ConnectionClosed, InvalidStatus, InvalidURI, WebSocketException
from websockets.sync.client import ClientConnection, connect

from dash_app.core import log, reports
from dash_app.core.address import nearby, sound_ws, to_ws
from dash_app.engine import errors, providers, transcribe
from dash_app.engine.errors import AnswerError
from dash_app.engine.sound import RATE

_log = log.get("speech")
_INVENTED = transcribe._INVENTED


@dataclass(frozen=True)
class TranscriptEvent:
    """One update from a speech engine.

    `kind` is one of: speech_start, interim, final, error, away, back.
    """

    kind: str
    text: str = ""
    turn_end: bool = False                # the service says that the speaker is done
    error: Optional[AnswerError] = None
    gone: bool = False                    # with an error: the line is down, not just one request


OnEvent = Callable[[TranscriptEvent], None]


def pcm16(block: np.ndarray) -> bytes:
    """Convert float32 samples in [-1, 1] to little-endian 16-bit PCM bytes."""
    if not len(block):
        return b""
    samples = np.clip(np.asarray(block, dtype=np.float32), -1.0, 1.0)
    return (samples * 32767.0).astype("<i2").tobytes()


def resample_16k_to_24k(block: np.ndarray) -> np.ndarray:
    """Fast linear upsample from 16 kHz to 24 kHz for APIs that require 24 kHz PCM."""
    data = np.asarray(block, dtype=np.float32)
    n = len(data)
    if n == 0:
        return data
    out_len = max(1, (n * 3) // 2)
    xp = np.arange(n, dtype=np.float32)
    x = np.linspace(0.0, max(0.0, n - 1.0), out_len, dtype=np.float32)
    return np.interp(x, xp, data).astype(np.float32)


def wav_bytes(audio: np.ndarray, rate: int = RATE, normalize: bool = True) -> bytes:
    """Wrap float32 mono audio in an in-memory 16-bit WAV file.

    Returns b"" when the clip is silent so no empty request leaves the computer.
    """
    data = np.asarray(audio, dtype=np.float32)
    if not len(data):
        return b""
    level = float(np.sqrt(np.mean(np.square(data, dtype=np.float64))))
    if level < 1e-5:
        return b""
    if normalize:
        data = np.clip(data * min(10.0, max(0.1, 0.08 / level)), -1.0, 1.0)
    else:
        data = np.clip(data, -1.0, 1.0)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes((data * 32767.0).astype("<i2").tobytes())
    return buf.getvalue()


def clean_transcript(text: str, language: str = "en") -> str:
    """Tidy one transcript without dropping non-Latin scripts."""
    text = " ".join((text or "").split())
    if not text:
        return ""
    lang = (language or "").strip().lower()
    if lang.startswith("en") or (not lang and text.isascii()):
        return transcribe.tidy(text)
    if text.lower().startswith(_INVENTED):
        return ""
    words = re.findall(r"\w+", text.lower())
    if not words:
        return ""
    if len(words) >= 12 and len(set(words)) / len(words) < 0.38:
        return ""
    return text


def check_key(key: str, label: str, required: bool = True,
              where: str = "Settings, Listening.") -> None:
    """Ensure a key is present when required and safe to place in an HTTP header."""
    if not key:
        if required:
            raise AnswerError("no_key", f"There is no {label} key yet.", f"Add one in {where}")
        return
    if not key.isascii() or any(ch.isspace() for ch in key):
        raise errors.odd_key()


def origin_of(url: str) -> str:
    """Scheme, host and optional port without any trailing API path."""
    parts = urlsplit(url.strip())
    return urlunsplit((parts.scheme, parts.netloc, "", "", ""))


def strip_v1(url: str) -> str:
    """Drop a trailing /v1 path segment so endpoints can append their own route."""
    cleaned = url.strip().rstrip("/")
    return cleaned[:-3] if cleaned.lower().endswith("/v1") else cleaned


def cap_terms(terms: Sequence[str], most: int = 100, room: int = 1000, longest: int = 50) -> List[str]:
    """As many of the words to expect as a service takes, the person's own first."""
    kept: List[str] = []
    for term in terms:
        if len(term) > longest:
            continue
        if len(kept) >= most or room < len(term) + 1:
            break
        kept.append(term)
        room -= len(term) + 1
    return kept


def http_json(method: str, url: str, headers: Dict[str, str], label: str, *,
              params: Optional[dict] = None, timeout: int = 12) -> dict:
    """Run one safe, non-redirecting JSON request on the shared keep-alive pool."""
    try:
        fn = providers.http_session().get if method.upper() == "GET" else providers.http_session().post
        with fn(url, params=params, headers=headers, auth=providers._as_it_is, stream=True,
                timeout=(8, timeout), proxies=providers._way(url), allow_redirects=False) as reply:
            if reply.status_code != 200:
                providers._stay(reply)
                raise errors.from_status(label, reply.status_code, providers._detail(reply))
            raw = providers._body(reply)
    except requests.Timeout as error:
        raise errors.timeout(label) from error
    except requests.RequestException as error:
        raise errors.offline(label) from error
    try:
        data = json.loads(raw)
    except ValueError as error:
        raise errors.wrong_address() from error
    if not isinstance(data, dict):
        raise errors.wrong_address()
    return data


def _status_detail(error: InvalidStatus) -> str:
    body = getattr(error.response, "body", b"") or b""
    if isinstance(body, (bytes, bytearray)):
        text = body[:300].decode("utf-8", errors="ignore")
    else:
        text = str(body)[:300]
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return str(parsed.get("error") or parsed.get("detail") or parsed.get("message") or text)[:300]
    except ValueError:
        pass
    return text


def open_ws(url: str, headers: Dict[str, str], provider_label: str,
            timeout: float = 10.0) -> ClientConnection:
    """Open a WebSocket with strict redirect refusal, header auth, and local proxy bypass."""
    if not sound_ws(url):
        raise errors.wrong_address()
    try:
        return connect(
            url,
            additional_headers=headers,
            proxy=None if nearby(url) else True,
            open_timeout=timeout,
            ping_interval=20,
            ping_timeout=20,
            close_timeout=4,
            max_size=4 << 20,
            compression=None,
        )
    except InvalidStatus as error:
        status = int(error.response.status_code)
        if 300 <= status < 400:
            raise errors.wrong_address() from error
        raise errors.from_status(provider_label, status, _status_detail(error)) from error
    except InvalidURI as error:
        raise errors.wrong_address() from error
    except TimeoutError as error:
        raise errors.timeout(provider_label) from error
    except (OSError, WebSocketException) as error:
        raise errors.offline(provider_label) from error


def safe_close(ws: Optional[ClientConnection]) -> None:
    """Close a WebSocket quietly; shutdown must never raise."""
    if ws is None:
        return
    try:
        ws.close()
    except Exception:
        pass


class ChunkBuffer:
    """Batch small microphone blocks into steady frames without holding back flushes."""

    def __init__(self, chunk_samples: int) -> None:
        self._chunk = chunk_samples
        self._pending = np.zeros(0, dtype=np.float32)

    def push(self, block: np.ndarray) -> list[np.ndarray]:
        data = np.asarray(block, dtype=np.float32)
        if not len(data):
            return []
        self._pending = np.concatenate([self._pending, data]) if len(self._pending) else data
        out = []
        while len(self._pending) >= self._chunk:
            out.append(self._pending[:self._chunk])
            self._pending = self._pending[self._chunk:]
        return out

    def drain(self) -> Optional[np.ndarray]:
        if not len(self._pending):
            return None
        tail = self._pending
        self._pending = np.zeros(0, dtype=np.float32)
        return tail


class LiveSTT:
    """Common shape for live speech engines used by Session and Practice."""

    streaming: bool = True
    turns: bool = False   # it can tell by itself that somebody is done speaking
    pending: int = 0      # pieces of speech that are still being written down

    def start(self, on_event: OnEvent) -> None:
        raise NotImplementedError

    def feed(self, block: np.ndarray) -> None:
        raise NotImplementedError

    def flush(self) -> None:
        """Hint that the speaker paused so the server finalizes right away."""

    def submit(self, audio: np.ndarray, strictness: int = 50) -> None:
        """One whole piece of speech, for services that take no stream."""

    def expect(self, terms: Sequence[str]) -> None:
        """Other names may come up now."""

    def unwritten(self) -> np.ndarray:
        """Sound that went in and never came back as text."""
        return np.zeros(0, np.float32)

    def stop(self) -> None:
        """Stop threads and close sockets promptly."""


class SocketSTT(LiveSTT):
    """One WebSocket to one service. The services differ only in the messages they send and expect."""

    label = ""
    where = "Settings, Listening."
    chunk = RATE // 10                      # samples in one message
    alive: Tuple[Optional[dict], float] = (None, 0.0)   # what to send when nothing was said for so many seconds

    def __init__(self, url: str, model: str, key: str, *, language: str = "en", terms: Sequence[str] = ()) -> None:
        self._url, self._model, self._key = url.rstrip("/"), model, key
        self._language = "" if (language or "").lower() == "auto" else language or ""
        self._terms = list(terms)
        self._on_event: OnEvent = lambda _event: None
        self._out: "queue.Queue[Any]" = queue.Queue(maxsize=256)
        self._chunks = ChunkBuffer(self.chunk)
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._ws: Any = None
        self._line = threading.Lock()

    # -- what each service fills in ------------------------------------------

    def _address(self) -> str:
        raise NotImplementedError

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._key}"}

    def _greet(self, ws: ClientConnection) -> None:
        """What has to be said before the first sound."""

    def _pack(self, block: np.ndarray) -> Any:
        return pcm16(block)

    def _end(self) -> Any:
        """Asks for the text of what was said so far."""
        return None

    def _bye(self) -> Any:
        return None

    def _tell_terms(self) -> Any:
        """Hands over other names in the middle of a talk. Without it they count from the next line on."""
        return None

    def _read(self, message: dict) -> None:
        raise NotImplementedError

    def _worn(self) -> bool:
        """The service closes this line soon, so a new one is better opened now."""
        return False

    # -- the same for all ----------------------------------------------------

    def _tell(self, kind: str, text: str = "", turn_end: bool = False) -> None:
        if kind == "final":
            text = clean_transcript(text, self._language or "auto")
        if text or kind == "speech_start":
            self._on_event(TranscriptEvent(kind, text, turn_end))

    def _fault(self, status: int, detail: str = "") -> None:
        self._on_event(TranscriptEvent("error", error=errors.from_status(self.label, status, detail)))

    def _open(self) -> ClientConnection:
        ws = open_ws(self._address(), self._headers(), self.label)
        try:
            self._greet(ws)
        except AnswerError:
            safe_close(ws)
            raise
        except TimeoutError as error:
            safe_close(ws)
            raise errors.timeout(self.label) from error
        except (OSError, WebSocketException) as error:
            safe_close(ws)
            raise errors.offline(self.label) from error
        return ws

    def _expect(self, ws: ClientConnection, wanted: Callable[[dict], bool]) -> None:
        """Wait for the message that says the service is ready."""
        ends = time.monotonic() + 10
        while time.monotonic() < ends and not self._stop.is_set():
            try:
                message = _message(ws.recv(timeout=0.25))
            except TimeoutError:
                continue
            if message and wanted(message):
                return
            if message and (message.get("error") or message.get("type") == "error"):
                error = message.get("error") or {}
                code = error.get("code") if isinstance(error, dict) else None
                raise errors.from_status(self.label, code if isinstance(code, int) else 500,
                                         str(error.get("message", "")) if isinstance(error, dict) else str(error))
        raise errors.timeout(self.label)

    def start(self, on_event: OnEvent) -> None:
        check_key(self._key, self.label, where=self.where)
        if not to_ws(self._url):
            raise errors.wrong_address()
        self._on_event = on_event
        self._stop.clear()
        self._ws = self._open()
        self._thread = threading.Thread(target=self._run, name=f"stt-{self.label.lower()}", daemon=True)
        self._thread.start()

    def _put(self, message: Any) -> None:
        if not message or self._stop.is_set():
            return
        while True:
            try:
                return self._out.put_nowait(message)
            except queue.Full:  # the line is too slow, so the oldest sound goes
                with contextlib.suppress(queue.Empty):
                    self._out.get_nowait()

    def feed(self, block: np.ndarray) -> None:
        for chunk in self._chunks.push(block):
            self._put(self._pack(chunk))

    def flush(self) -> None:
        tail = self._chunks.drain()
        if tail is not None:
            self._put(self._pack(tail))
        self._put(self._end())

    def expect(self, terms: Sequence[str]) -> None:
        self._terms = list(terms)
        self._put(self._tell_terms())

    def _send(self, ws: ClientConnection, done: threading.Event) -> None:
        idle, after = self.alive
        sent = time.monotonic()
        while not self._stop.is_set() and not done.is_set():
            try:
                message = self._out.get(timeout=0.1)
            except queue.Empty:
                if not after or time.monotonic() - sent < after:
                    continue
                message = idle
            try:
                ws.send(message if isinstance(message, bytes) else json.dumps(message))
            except Exception:  # the reader sees the same and tells it
                return
            sent = time.monotonic()

    def _run(self) -> None:
        while not self._stop.is_set():
            ws, done, down = self._ws, threading.Event(), False
            if ws is None:
                return
            sender = threading.Thread(target=self._send, args=(ws, done), name="stt-send", daemon=True)
            sender.start()
            try:
                while not self._stop.is_set() and not self._worn():
                    try:
                        message = _message(ws.recv(timeout=0.2))
                    except TimeoutError:
                        continue
                    if message:
                        self._read(message)
            except (ConnectionClosed, OSError, WebSocketException):
                down = True
            except Exception as error:  # an odd message must not end the listening without a word
                _log.warning("%s sent something odd: %s", self.label, type(error).__name__)
                reports.tell(error)
                down = True
            finally:
                done.set()
                safe_close(ws)
                sender.join(timeout=1.5)
            if self._stop.is_set():
                return
            try:
                if down:
                    raise errors.offline(self.label)
                fresh = self._open()
            except AnswerError as error:
                if not self._stop.is_set():
                    self._on_event(TranscriptEvent("error", error=error, gone=True))
                return
            with self._line:
                if self._stop.is_set():
                    safe_close(fresh)
                    return
                self._ws = fresh

    def stop(self) -> None:
        self._stop.set()
        with self._line:
            ws, self._ws = self._ws, None
        if ws is not None and self._bye():
            with contextlib.suppress(Exception):
                ws.send(json.dumps(self._bye()))
        safe_close(ws)
        thread, self._thread = self._thread, None
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=2)


def write_clip(engine: LiveSTT, audio: np.ndarray, wait: float = 12.0) -> str:
    """The text of one finished recording, through a service that otherwise listens live."""
    parts: List[str] = []
    partial, done, trouble = "", threading.Event(), []  # type: ignore[var-annotated]

    def on_event(event: TranscriptEvent) -> None:
        nonlocal partial
        if event.kind == "final":
            parts.append(event.text)
            partial = ""
            done.set()
        elif event.kind == "interim":
            partial = event.text
        elif event.kind == "error":
            trouble.append(event.error)
            done.set()

    engine.start(on_event)
    try:
        for at in range(0, len(audio), RATE // 10):
            engine.feed(audio[at:at + RATE // 10])
        engine.feed(np.zeros(RATE // 2, np.float32))  # a little silence, so that the last word counts as finished
        engine.flush()
        ends = time.monotonic() + wait
        while done.wait(max(0.0, min(wait, ends - time.monotonic()))) and not trouble:
            done.clear()  # a long recording comes back in several pieces
            wait = 0.8
    finally:
        engine.stop()
    text = " ".join(filter(None, [*parts, partial])).strip()
    if trouble and not text:
        raise trouble[0]
    return text


def _message(raw: Any) -> Optional[dict]:
    """Some services send their JSON as bytes."""
    try:
        message = json.loads(raw)
    except (ValueError, TypeError):
        return None
    return message if isinstance(message, dict) else None
