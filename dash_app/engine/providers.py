"""Talk to every company Dash knows, to Ollama and to servers of one's own, over streaming HTTP.

A conversation is a list of `Message`. Each provider turns it into its own
format. Keys always travel in headers, never in a URL, so they cannot end up
in an error message or a log.
"""

from __future__ import annotations

import contextlib
import http.cookiejar
import json
import re
import threading
import time
import uuid
from dataclasses import dataclass
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

import requests
from requests.adapters import HTTPAdapter
import urllib3

from dash_app.core.address import nearby, sound
from dash_app.core.companies import COMPANIES
from dash_app.engine import errors

NAMES = {**{name: one.label for name, one in COMPANIES.items()}, "gemini": "Gemini",
         "ollama": "Ollama", "other": "Your provider"}
_REFUSED = ("content_filter", "safety", "prohibited_content", "blocklist", "recitation", "spii", "refusal")
MOST = 60_000          # letters of one answer, many times what Dash asks for. More would stop the window.
_MOST_BYTES = 4 << 20  # of one line or one list. A server cannot fill the memory with more.
CUT = " …"  # ends an answer that reached its length limit
NEEDS_KEY = tuple(COMPANIES)  # a server of your own may not ask for one
OnText = Callable[[str], None]
_DIRECT = {"http": None, "https": None, "all": None}  # past any proxy the computer has set
_VISIT = str(uuid.uuid4())  # Command Code wants to know which requests belong together. New each time Dash opens.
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
    """The chat format that everyone but Claude and Gemini shares."""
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
    elif request.provider == "openai":  # thinks first, and picks its own creativity
        body["max_completion_tokens"] = body.pop("max_tokens") + 2000
        body["reasoning_effort"] = "low"
        del body["temperature"]
    elif request.provider == "deepseek":
        body["thinking"] = {"type": "disabled"}  # nobody can wait for it in a conversation
    elif request.provider == "openrouter":
        body["max_tokens"] += 1500
        body["reasoning"] = {"effort": "low", "exclude": True}
    elif request.provider in ("opencode", "commandcode"):  # models of many makers, with rules of their own
        body["max_tokens"] += 1500
        del body["temperature"]
    return body


# Claude passes a question on to another of its models when one refuses it by mistake. These know how.
_PASSES_ON = ("claude-opus-5-6", "claude-sonnet-5-6", "claude-fable-5-2", "claude-opus-5-5", "claude-sonnet-5-5")


def _claude_body(request: Request, messages: Sequence[Message]) -> dict:
    out: List[dict] = []
    for message in messages:
        if message.role == "system":
            continue
        content: List[dict] = [{"type": "text", "text": message.text}]
        if message.image:
            mime, data = message.image
            content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": mime, "data": data}})
        out.append({"role": message.role, "content": content})
    body = {"model": request.model, "messages": out, "stream": True,
            "max_tokens": request.max_tokens + 8000}  # it thinks first, and that counts as well
    if system := "\n\n".join(m.text for m in messages if m.role == "system"):
        body["system"] = system
    if "-4-5" not in request.model:
        body["output_config"] = {"effort": "low"}
    if request.model in _PASSES_ON:
        body["fallbacks"] = "default"
    return body


def _plainer(body: dict, renamed: bool = False) -> Optional[dict]:
    """The same question without the wishes that only some models understand. None when there were none."""
    out = {name: value for name, value in body.items() if name not in (
        "temperature", "reasoning_effort", "include_reasoning", "reasoning", "thinking", "output_config", "fallbacks")}
    if renamed and "max_tokens" in out:  # newer models take their limit under another name
        out["max_completion_tokens"] = out.pop("max_tokens") + 600
    if "generationConfig" in out:
        out["generationConfig"] = {name: value for name, value in body["generationConfig"].items() if name == "maxOutputTokens"}
    return out if out != body else None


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
    if request.model.startswith(("gemini-3", "gemini-4", "gemini-helium")):
        config["thinkingConfig"] = {"thinkingLevel": "low"}
    else:
        config["temperature"] = request.creativity
    return {"systemInstruction": {"parts": [{"text": system}]},
            "contents": contents, "generationConfig": config}


def _delta(provider: str, event: dict) -> str:
    try:
        if provider == "claude":
            return event["delta"]["text"] if event["delta"]["type"] == "text_delta" else ""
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
        if provider == "claude":
            return event["type"] != "ping"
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
        if provider == "claude":
            return event["delta"].get("stop_reason") or ""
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


def _headers(provider: str, key: str, body: Optional[dict] = None) -> Dict[str, str]:
    if not key:
        return {}
    if not key.isascii() or any(letter.isspace() for letter in key):
        raise errors.odd_key()
    if provider == "gemini":
        return {"x-goog-api-key": key}
    if provider == "claude":
        found = {"x-api-key": key, "anthropic-version": "2026-10-21"}
        return {**found, "anthropic-beta": "server-side-fallback-2026-07-01"} if "fallbacks" in (body or {}) else found
    found = {"Authorization": f"Bearer {key}"}
    return {**found, "CommandCode-Session-Id": _VISIT} if provider == "commandcode" else found


def _way(url: str) -> Optional[dict]:
    """A machine of the person's own is asked directly, so that no proxy reads along."""
    return dict(_DIRECT) if nearby(url) else None


def _detail(reply: requests.Response) -> str:
    """What the provider says about it, with its codes. Only read by Dash, never shown."""
    try:
        said = json.loads(_body(reply))
        said = said[0] if isinstance(said, list) and said else said
        return str(said.get("error") or said.get("message") or "")[:3000]
    except (ValueError, AttributeError, errors.AnswerError, requests.RequestException):
        return ""


_WAITS = re.compile(r"(?:retrydelay\W+|try again in |retry in )(?:(\d+)h)?(?:(\d+)m(?!s))?(?:([\d.]+)s)?", re.IGNORECASE)


def _wait(reply: requests.Response, detail: str) -> float:
    """After how many seconds the provider wants to hear from Dash again. 0 when it does not say."""
    with contextlib.suppress(ValueError):
        if said := float(reply.headers.get("Retry-After", "")):
            return max(0.0, said)
    with contextlib.suppress(ValueError):
        if reset := float(reply.headers.get("X-RateLimit-Reset", "")):
            return max(0.0, reset / (1000 if reset > 1e11 else 1) - time.time())
    if found := _WAITS.search(detail):
        hours, minutes, seconds = (float(part or 0) for part in found.groups())
        return hours * 3600 + minutes * 60 + seconds
    return 0.0


def _refused(name: str, reply: requests.Response) -> errors.AnswerError:
    detail = _detail(reply)
    return errors.from_status(name, reply.status_code, detail, _wait(reply, detail))


def _broke(name: str, error: object, began: bool) -> errors.AnswerError:
    """The provider reported a fault in the middle of its reply, where no status can tell what it was."""
    code = error.get("code") if isinstance(error, dict) else None
    known = errors.from_status(name, code if isinstance(code, int) else 0, str(error))
    return errors.halted(name) if began or known.kind == "rejected" else known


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
    elif request.provider == "claude":
        url, body = f"{base}/messages", _claude_body(request, messages)
    else:
        url = f"{base}/v1/chat/completions" if request.provider == "ollama" \
            else f"{base}/chat/completions"
        body = _chat_body(request, messages)
    whole, answer, ending, tells = "", "", "", request.provider != "other"

    def post() -> requests.Response:
        return http_session().post(url, json=body, headers=_headers(request.provider, request.key, body), auth=_as_it_is,
                                   timeout=(8, request.timeout), stream=True, proxies=_way(url), allow_redirects=False)

    try:
        reply = post()
        if reply.status_code in (400, 422):
            with reply:
                refused = _refused(name, reply)
            plain = _plainer(body, renamed=request.provider == "other")
            if refused.kind != "rejected" or plain is None:
                raise refused
            body = plain
            reply = post()
        with reply:
            if reply.status_code != 200:
                _stay(reply)
                if request.provider == "ollama" and reply.status_code == 404:
                    raise errors.no_local_model(request.model)
                raise _refused(name, reply)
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
                    raise _broke(name, event["error"], bool(answer))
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
    base, company = url.rstrip("/"), COMPANIES.get(provider)
    path = f"{base}/v1/models" if provider == "ollama" else f"{base}/models"
    if company and company.listing and base == company.url:
        path = company.listing
    params = {"gemini": {"pageSize": 200}, "claude": {"limit": 1000}}.get(provider)

    def fetch(where: str, **more) -> requests.Response:
        call = http_session().post if more.get("json") else http_session().get
        return call(where, headers=_headers(provider, key), auth=_as_it_is, stream=True, timeout=(8, timeout),
                    proxies=_way(where), allow_redirects=False, **more)

    try:
        # Some show their list to everybody, so it says nothing about the key.
        if provider == "openrouter":
            with fetch(f"{base}/key") as reply:
                if reply.status_code != 200:
                    _stay(reply)
                    raise _refused(name, reply)
        elif provider in ("opencode", "commandcode"):  # a model that does not exist costs nothing
            with fetch(f"{base}/chat/completions", json={"model": "dash-key-check", "max_tokens": 1,
                                                         "messages": [{"role": "user", "content": "Hi"}]}) as reply:
                _stay(reply)
                if reply.status_code in (401, 403) or reply.status_code >= 500:
                    raise _refused(name, reply)
        with fetch(path, params=params) as reply:
            if reply.status_code != 200:
                _stay(reply)
                raise _refused(name, reply)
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
    found = data.get("data") or data.get("models") or []
    if provider == "ollama" and not found:
        raise errors.no_local_model()
    if provider == "gemini":
        return sorted(m["name"].removeprefix("models/") for m in found
                      if "generateContent" in m.get("supportedGenerationMethods", []))
    skip = ("whisper", "guard", "orpheus", "tts", "embed")
    found = [m for m in found if "/chat/completions" in (m.get("supported_endpoints") or ["/chat/completions"])
             and m.get("type", "chat") in ("chat", "model")]
    listed = sorted(str(m.get("id") or m.get("name")) for m in found)
    return [one for one in listed if not any(word in one.lower() for word in skip)
            and (not company or re.search(company.keeps, one))]
