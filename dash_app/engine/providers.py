"""Talk to Groq, Gemini, Ollama and OpenAI-compatible servers over streaming HTTP.

A conversation is a list of `Message`. Each provider turns it into its own
format. Keys always travel in headers, never in a URL, so they cannot end up
in an error message or a log.
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Tuple

import requests
import urllib3

from dash_app.engine import errors

NAMES = {"groq": "Groq", "gemini": "Gemini", "ollama": "Ollama", "other": "Your provider"}
_REFUSED = ("content_filter", "safety", "prohibited_content", "blocklist", "recitation", "spii")
CUT = " …"  # ends an answer that reached its length limit
NEEDS_KEY = ("groq", "gemini")  # a server of your own may not ask for one
OnText = Callable[[str], None]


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
    if getattr(reply.raw, "chunked", False):
        yield from reply.iter_content(chunk_size=None)
        return
    try:
        while block := reply.raw.read1(1 << 16, decode_content=True):
            yield block
    except urllib3.exceptions.HTTPError as error:
        raise requests.ConnectionError(error) from error


def _lines(reply: requests.Response) -> Iterator[bytes]:
    pending = b""
    for block in _blocks(reply):
        *lines, pending = (pending + block).split(b"\n")
        yield from lines
        yield b""  # a moment to look whether anybody still waits
    yield pending  # some servers leave out the last line break


def _events(reply: requests.Response, cancel: threading.Event) -> Iterator[dict]:
    """Decode server-sent events as UTF-8, as soon as each line arrives."""
    for line in _lines(reply):
        if cancel.is_set():
            return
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
        return event["choices"][0]["delta"].get("content") or ""
    except (KeyError, IndexError, TypeError):
        return ""


def _ending(provider: str, event: dict) -> Optional[str]:
    """Why the provider stopped, "" while it goes on, or None if it never says."""
    if (event.get("promptFeedback") or {}).get("blockReason"):
        return "safety"
    try:
        if provider == "gemini":
            return event["candidates"][0].get("finishReason") or ""
        choice = event["choices"][0]
        return choice["finish_reason"] or "" if "finish_reason" in choice else None
    except (KeyError, IndexError, TypeError):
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


def _detail(reply: requests.Response) -> str:
    try:
        return str(reply.json().get("error", ""))[:300]
    except (ValueError, AttributeError):
        return ""


def stream(request: Request, messages: Sequence[Message], on_text: OnText,
           cancel: Optional[threading.Event] = None) -> str:
    """Ask for an answer. `on_text` receives the whole answer so far, repeatedly."""
    name = NAMES[request.provider]
    cancel = cancel or threading.Event()
    if request.provider in NEEDS_KEY and not request.key:
        raise errors.no_key(name)
    if not request.model:
        raise errors.no_model(name)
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
        return requests.post(url, json=body, headers=_headers(request.provider, request.key),
                             timeout=(8, request.timeout), stream=True)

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
                if request.provider == "ollama" and reply.status_code == 404:
                    raise errors.no_local_model(request.model)
                raise errors.from_status(name, reply.status_code, _detail(reply))
            if "text/html" in reply.headers.get("Content-Type", ""):
                raise errors.wrong_address()
            for event in _events(reply, cancel):
                if cancel.is_set():
                    break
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
                        on_text(answer)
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
    base = url.rstrip("/")
    path = f"{base}/v1/models" if provider == "ollama" else f"{base}/models"
    params = {"pageSize": 200} if provider == "gemini" else None
    try:
        reply = requests.get(path, params=params, headers=_headers(provider, key),
                             timeout=(8, timeout))
    except requests.Timeout as error:
        raise errors.timeout(name) from error
    except requests.RequestException as error:
        raise errors.offline(name) from error
    if reply.status_code != 200:
        raise errors.from_status(name, reply.status_code, _detail(reply))
    try:
        data = reply.json()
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
