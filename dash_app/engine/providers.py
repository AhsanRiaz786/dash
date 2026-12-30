"""Talk to Groq, Gemini, Ollama and OpenAI-compatible servers over streaming HTTP.

A conversation is a list of `Message`. Each provider turns it into its own
format. Keys always travel in headers, never in a URL, so they cannot end up
in an error message or a log.
"""

from __future__ import annotations

import http.cookiejar
import json
import threading
import time
from dataclasses import dataclass
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

import requests
from requests.adapters import HTTPAdapter
import urllib3

from dash_app.core.address import nearby, sound
from dash_app.engine import errors

NAMES = {"groq": "Groq", "gemini": "Gemini", "ollama": "Ollama", "other": "Your provider"}
_REFUSED = ("content_filter", "safety", "prohibited_content", "blocklist", "recitation", "spii")
MOST = 60_000          # letters of one answer, many times what Dash asks for. More would stop the window.
_MOST_BYTES = 4 << 20  # of one line or one list. A server cannot fill the memory with more.
CUT = " …"  # ends an answer that reached its length limit
NEEDS_KEY = ("groq", "gemini")  # a server of your own may not ask for one
OnText = Callable[[str], None]
_DIRECT = {"http": None, "https": None, "all": None}  # past any proxy the computer has set
_pool_lock = threading.Lock()
_session: Optional[requests.Session] = None


def http_session() -> requests.Session:
    """One shared session so repeat calls skip TCP and TLS handshakes.

    Cookies are refused and `.netrc` is ignored so nothing bleeds across calls.
    """
    global _session
    with _pool_lock:
        if _session is None:
            session = requests.Session()
            adapter = HTTPAdapter(pool_connections=16, pool_maxsize=16)
            session.mount("http://", adapter)
            session.mount("https://", adapter)
            session.auth = _as_it_is
            session.cookies.set_policy(http.cookiejar.DefaultCookiePolicy(allowed_domains=[]))
            _session = session
        return _session


def close_pools() -> None:
    """Drop all pooled HTTP connections."""
    global _session
    with _pool_lock:
        if _session is not None:
            _session.close()
            _session = None


@dataclass(frozen=True)
class Message:
    role: str                                 # system, user or assistant
    text: str
    image: Optional[Tuple[str, str]] = None   # (mime type, base64 data)


@dataclass(frozen=True)
class Request:
    provider: str
    url: str
    model: str
    key: str = ""
    max_tokens: int = 1024
    creativity: float = 0.2
    timeout: int = 45


def _blocks(reply: requests.Response) -> Iterator[bytes]:
    """Bytes as they arrive, also from a server that does not send them in chunks."""
    try:
        if getattr(reply.raw, "chunked", False):
            yield from reply.raw.read_chunked(1 << 16, decode_content=True)
            return
        while block := reply.raw.read1(1 << 16, decode_content=True):
            yield block
    except urllib3.exceptions.HTTPError as error:
        raise requests.ConnectionError(error) from error


def _body(reply: requests.Response) -> bytes:
    """All of a short reply."""
    found = b""
    for block in _blocks(reply):
        found += block
        if len(found) > _MOST_BYTES:
            raise errors.wrong_address()
    return found


def _lines(reply: requests.Response) -> Iterator[bytes]:
    pending = b""
    for block in _blocks(reply):
        *lines, pending = (pending + block).split(b"\n")
        if len(pending) > _MOST_BYTES:
            raise requests.ConnectionError("a line without an end")
        yield from lines
        yield b""  # a moment to look whether anybody still waits
    yield pending  # some servers leave out the last line break


def _events(reply: requests.Response, cancel: threading.Event) -> Iterator[dict]:
    """Decode server-sent events as UTF-8, as soon as each line arrives. Empty when nothing was said."""
    for line in _lines(reply):
        if cancel.is_set():
            return
        yield {}
        if line:
            data = line.strip()
            if not data.startswith(b"data:"):
                continue
            data = data[5:].strip()
            if data == b"[DONE]":
                yield {"done": True}
            if data in (b"", b"[DONE]"):
                continue
            try:
                event = json.loads(data)
            except ValueError:
                continue
            if isinstance(event, dict):
                yield event


def _chat_body(request: Request, messages: Sequence[Message]) -> dict:
    """The chat format that everyone but Gemini shares."""
    out: List[dict] = []
    for message in messages:
        content: object = message.text
        if message.image:
            mime, data = message.image
            content = [{"type": "text", "text": message.text},
                       {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}}]
        out.append({"role": message.role, "content": content})
    body = {"model": request.model, "messages": out, "stream": True,
            "temperature": request.creativity, "max_tokens": request.max_tokens}
    if request.provider == "groq":
        body["max_completion_tokens"] = body.pop("max_tokens")
        if "gpt-oss" in request.model:
            # These models think first; keep that short and give it its own room.
            body["max_completion_tokens"] += 600
            body.update(reasoning_effort="low", include_reasoning=False)
        elif request.model.startswith("qwen/"):
            body["reasoning_effort"] = "none"
    return body


def _gemini_body(request: Request, messages: Sequence[Message]) -> dict:
    system = "\n\n".join(m.text for m in messages if m.role == "system")
    contents = []
    for message in messages:
        if message.role == "system":
            continue
        parts: List[dict] = [{"text": message.text}]
        if message.image:
            mime, data = message.image
            parts.append({"inline_data": {"mime_type": mime, "data": data}})
        contents.append({"role": "model" if message.role == "assistant" else "user",
                         "parts": parts})
    config: Dict[str, object] = {"maxOutputTokens": request.max_tokens + 600}
    if request.model.startswith("gemini-3"):
        config["thinkingConfig"] = {"thinkingLevel": "low"}
    else:
        config["temperature"] = request.creativity
    return {"systemInstruction": {"parts": [{"text": system}]},
            "contents": contents, "generationConfig": config}


def _delta(provider: str, event: dict) -> str:
    try:
        if provider == "gemini":
            parts = event["candidates"][0]["content"]["parts"]
            return "".join(part.get("text", "") for part in parts if not part.get("thought"))
        said = event["choices"][0]["delta"]["content"]
        if isinstance(said, list):  # some servers send their text in parts
            said = "".join(part.get("text") or "" for part in said)
        return said if isinstance(said, str) else ""
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""


def _alive(provider: str, event: dict) -> bool:
    """The model is at work, also while it only thinks. A server that merely keeps the line open is not."""
    try:
        if provider == "gemini":
            return bool(event["candidates"][0])
        return any(value for name, value in event["choices"][0]["delta"].items() if name != "role")
    except (KeyError, IndexError, TypeError, AttributeError):
        return False


def _ending(provider: str, event: dict) -> Optional[str]:
    """Why the provider stopped, "" while it goes on, or None if it never says."""
    try:
        if (event.get("promptFeedback") or {}).get("blockReason"):
            return "safety"
        if provider == "gemini":
            return event["candidates"][0].get("finishReason") or ""
        choice = event["choices"][0]
        return choice["finish_reason"] or "" if "finish_reason" in choice else None
    except (KeyError, IndexError, TypeError, AttributeError):
        return ""


def _spoken(answer: str) -> str:
    """The answer without the thinking that some local models write in front of it."""
    start = answer.lstrip()
    if start.startswith("<think>"):
        return start.partition("</think>")[2].lstrip()
    return "" if "<think>".startswith(start) else answer


def _headers(provider: str, key: str) -> Dict[str, str]:
    if not key:
        return {}
    if not key.isascii() or any(letter.isspace() for letter in key):
        raise errors.odd_key()
    return {"x-goog-api-key": key} if provider == "gemini" else {"Authorization": f"Bearer {key}"}


def _way(url: str) -> Optional[dict]:
    """A machine of the person's own is asked directly, so that no proxy reads along."""
    return dict(_DIRECT) if nearby(url) else None


def _detail(reply: requests.Response) -> str:
    try:
        return str(json.loads(_body(reply)).get("error", ""))[:300]
    except (ValueError, AttributeError, errors.AnswerError, requests.RequestException):
        return ""


def _as_it_is(request: requests.PreparedRequest) -> requests.PreparedRequest:
    """Without this, passwords from a .netrc file of other programs would go along."""
    return request


def _stay(reply: requests.Response) -> None:
    """A server that sends Dash elsewhere is not followed: the question and the key are only for this one."""
    if 300 <= reply.status_code < 400:
        raise errors.wrong_address()


def in_cloud(model: str) -> bool:
    """Ollama passes the questions for these models on to servers of its own."""
    _name, tagged, tag = model.lower().rpartition(":")
    return bool(tagged) and (tag == "cloud" or tag.endswith("-cloud"))


def stream(request: Request, messages: Sequence[Message], on_text: OnText,
           cancel: Optional[threading.Event] = None) -> str:
    """Ask for an answer. `on_text` receives the whole answer so far, repeatedly."""
    name = NAMES[request.provider]
    cancel = cancel or threading.Event()
    if request.provider in NEEDS_KEY and not request.key:
        raise errors.no_key(name)
    if not request.model:
        raise errors.no_model(name)
    if not sound(request.url):
        raise errors.wrong_address()
    base = request.url.rstrip("/")
    if request.provider == "gemini":
        url = f"{base}/models/{request.model}:streamGenerateContent?alt=sse"
        body = _gemini_body(request, messages)
    else:
        url = f"{base}/v1/chat/completions" if request.provider == "ollama" \
            else f"{base}/chat/completions"
        body = _chat_body(request, messages)
    whole, answer, ending, tells = "", "", "", request.provider != "other"

    def post() -> requests.Response:
        return http_session().post(url, json=body, headers=_headers(request.provider, request.key), auth=_as_it_is,
                                   timeout=(8, request.timeout), stream=True, proxies=_way(url), allow_redirects=False)

    try:
        reply = post()
        if request.provider == "other" and reply.status_code == 400 and "max_tokens" in body:
            # Newer models take their limit under another name and fix the creativity themselves.
            reply.close()
            body["max_completion_tokens"] = body.pop("max_tokens") + 600
            body.pop("temperature")
            reply = post()
        with reply:
            if reply.status_code != 200:
                _stay(reply)
                if request.provider == "ollama" and reply.status_code == 404:
                    raise errors.no_local_model(request.model)
                raise errors.from_status(name, reply.status_code, _detail(reply))
            if "text/html" in reply.headers.get("Content-Type", ""):
                raise errors.wrong_address()
            moved = time.monotonic()
            for event in _events(reply, cancel):
                if cancel.is_set():
                    break
                if _alive(request.provider, event):
                    moved = time.monotonic()
                elif time.monotonic() - moved > request.timeout:
                    raise requests.Timeout("nothing but signs of life")
                if not event:
                    continue
                if event.get("done"):
                    ending = ending or "stop"
                    continue
                if event.get("error"):
                    raise errors.halted(name)
                reason = _ending(request.provider, event)
                tells, ending = tells or reason is not None, reason or ending
                piece = _delta(request.provider, event)
                if piece:
                    whole += piece
                    answer = _spoken(whole)
                    if answer:
                        on_text(answer[:MOST])
                    if len(whole) > MOST:
                        answer, ending = answer[:MOST], "length"
                        break
    except requests.RequestException as error:
        if cancel.is_set():
            return answer.strip()
        if answer:
            raise errors.halted(name) from error
        slow = isinstance(error, requests.Timeout) or "timed out" in str(error).lower()
        raise (errors.timeout(name) if slow else errors.offline(name)) from error
    if ending.lower() in _REFUSED and not cancel.is_set():
        raise errors.blocked(name)
    if not answer.strip() and not cancel.is_set():
        raise errors.empty(name)
    if tells and not ending and not cancel.is_set():
        raise errors.halted(name)  # the line went dead before the provider said it was finished
    return answer.strip() + (CUT if ending.lower() in ("length", "max_tokens") else "")


def models(provider: str, url: str, key: str = "", timeout: int = 12) -> List[str]:
    """List the models a key can use. Doubles as the "test my key" check."""
    name = NAMES[provider]
    if provider in NEEDS_KEY and not key:
        raise errors.no_key(name)
    if not sound(url):
        raise errors.wrong_address()
    base = url.rstrip("/")
    path = f"{base}/v1/models" if provider == "ollama" else f"{base}/models"
    params = {"pageSize": 200} if provider == "gemini" else None
    try:
        with http_session().get(path, params=params, headers=_headers(provider, key), auth=_as_it_is, stream=True,
                                timeout=(8, timeout), proxies=_way(path), allow_redirects=False) as reply:
            if reply.status_code != 200:
                _stay(reply)
                raise errors.from_status(name, reply.status_code, _detail(reply))
            found = _body(reply)
    except requests.Timeout as error:
        raise errors.timeout(name) from error
    except requests.RequestException as error:
        raise errors.offline(name) from error
    try:
        data = json.loads(found)
    except ValueError as error:
        raise errors.wrong_address() from error
    if not isinstance(data, dict):
        raise errors.wrong_address()
    found = data.get("models" if provider == "gemini" else "data") or []
    if provider == "ollama" and not found:
        raise errors.no_local_model()
    if provider == "gemini":
        return sorted(m["name"].removeprefix("models/") for m in found
                      if "generateContent" in m.get("supportedGenerationMethods", []))
    skip = ("whisper", "guard", "orpheus", "tts", "embed")
    return sorted(m["id"] for m in found
                  if not any(word in m["id"].lower() for word in skip))
