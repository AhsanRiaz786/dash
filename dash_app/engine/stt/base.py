"""Shared types, audio helpers, and safe WebSocket setup for speech-to-text."""

from __future__ import annotations

import io
import json
import re
import wave
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple
from urllib.parse import urlsplit, urlunsplit

import numpy as np
import requests
from websockets.exceptions import InvalidStatus, InvalidURI, WebSocketException
from websockets.sync.client import ClientConnection, connect

from dash_app.core.address import nearby, sound_ws
from dash_app.engine import errors, providers, transcribe
from dash_app.engine.errors import AnswerError
from dash_app.engine.sound import RATE

CS_KEYTERMS: Tuple[str, ...] = (
    "hash table", "binary search tree", "linked list", "priority queue", "min-heap",
    "mutex", "semaphore", "deadlock", "race condition", "DFS", "BFS", "dynamic programming",
    "TCP", "UDP", "HTTP", "WebSocket", "REST", "GraphQL", "gRPC", "SQL", "PostgreSQL",
    "Redis", "Kafka", "Kubernetes", "Docker", "CI/CD", "React hooks", "closures",
    "async await", "microservices", "load balancer", "system design",
)
PROMPT_HINT = transcribe._HINT
_INVENTED = transcribe._INVENTED


@dataclass(frozen=True)
class TranscriptEvent:
    """One update from a speech engine.

    `kind` is one of: speech_start, interim, eager, resumed, final, error.
    """

    kind: str
    text: str = ""
    turn_end: bool = False
    error: Optional[AnswerError] = None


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


def cap_keyterms(terms: Tuple[str, ...] = CS_KEYTERMS, max_terms: int = 100,
                 max_chars: int = 1000) -> Tuple[str, ...]:
    """Trim keyterms to a provider's count and character budget."""
    kept = []
    used = 0
    for term in terms:
        if len(kept) >= max_terms:
            break
        extra = len(term) + (1 if kept else 0)
        if used + extra > max_chars:
            break
        kept.append(term)
        used += extra
    return tuple(kept)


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

    def start(self, on_event: OnEvent) -> None:
        raise NotImplementedError

    def feed(self, block: np.ndarray) -> None:
        raise NotImplementedError

    def flush(self) -> None:
        """Hint that the speaker paused so the server finalizes right away."""

    def stop(self) -> None:
        """Stop threads and close sockets promptly."""
