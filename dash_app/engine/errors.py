"""What can go wrong when asking for an answer, in words a person can act on."""

from __future__ import annotations

import math


class AnswerError(RuntimeError):
    """`kind` drives the interface; `message` and `fix` are shown as they are."""

    def __init__(self, kind: str, message: str, fix: str = "") -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.fix = fix
        self.provider = ""   # who it was about, once that is known


def no_key(name: str) -> AnswerError:
    return AnswerError("no_key", f"There is no {name} key yet.", "Add one in Settings, AI account.")


def no_model(name: str) -> AnswerError:
    return AnswerError("no_model", f"Dash does not know which model {name} should use.",
                       "Choose one, and Dash remembers it.")


def no_local_model(name: str = "") -> AnswerError:
    """Ollama is open, but has nothing to answer with."""
    title = f"Ollama does not have the model {name} yet." if name else "Ollama is open but has no model yet."
    return AnswerError("no_model", title, "Download one in Ollama, or choose another provider.")


def offline(name: str) -> AnswerError:
    if name == "Ollama":
        return AnswerError("offline", "Ollama is not running.",
                           "Open Ollama, or install it first. Then try again.")
    if name == "Your provider":
        return AnswerError("offline", "Nothing answered at this address.",
                           "Check the address, and that its server is running.")
    return AnswerError("offline", f"Dash can't reach {name}.",
                       "Check your internet connection, then try again.")


def odd_key() -> AnswerError:
    return AnswerError("bad_key", "This key has a space or an odd character in it.",
                       "Copy it again, without anything around it.")


def wrong_address() -> AnswerError:
    return AnswerError("address", "This address does not answer like a provider.",
                       "Check it once more. It often ends in /v1.")


def timeout(name: str) -> AnswerError:
    return AnswerError("timeout", f"{name} took too long to answer.",
                       "Ask again, or switch to a faster model.")


def halted(name: str) -> AnswerError:
    return AnswerError("timeout", f"{name} stopped in the middle of the answer.", "Ask again.")


def empty(name: str) -> AnswerError:
    return AnswerError("empty", f"{name} sent back an empty answer.", "Ask again.")


def odd(name: str) -> AnswerError:
    return AnswerError("empty", f"{name} sent back something Dash can't read.",
                       "Ask again, or switch to another model.")


def stayed_home() -> AnswerError:
    """A follow-up to an answer that no company has seen, while a company answers now."""
    return AnswerError("private", "That answer stayed on your own computer.",
                       "To keep it there, Dash did not send it to a company. Ask the whole question again, "
                       "or go back to the provider that wrote it.")


def notes_at_home() -> AnswerError:
    return AnswerError("private", "These notes stayed on your own computer.",
                       "They were written here, so Dash did not send them to a company. Choose Ollama in Settings, "
                       "AI account, to ask about them.")


def no_notes() -> AnswerError:
    return AnswerError("no_notes", "There are no meeting notes yet.",
                       "Turn on Take notes in Meetings, and listen to your next one.")


def blocked(name: str) -> AnswerError:
    return AnswerError("blocked", f"{name} did not want to answer this.",
                       "Its own safety rules stopped it. Ask in another way.")


_SPENT = ("insufficient_quota", "credit_balance", "credit balance", "spend_limit", "spend limit", "usage_limit_exceeded",
          "insufficient balance", "insufficient credits", "insufficient_credits", "payment_required")
_DAILY = ("perday", "per day", "per_day", "per-day", "quota_exceeded", "daily")
_BUSY = ("overload", "slow_down", "high demand", "at capacity")
_TOO_LONG = ("context_length", "context length", "maximum context", "prompt is too long", "too many tokens")


def _span(seconds: float) -> str:
    """12 seconds, 4 minutes, 3 hours: never shorter than it is."""
    for size, word in ((3600, "hour"), (60, "minute"), (1, "second")):
        if seconds > size * 1.5 or size == 1:
            count = max(1, math.ceil(seconds / size))
            return f"{count} {word}{'' if count == 1 else 's'}"
    return ""


def spent(name: str) -> AnswerError:
    """Nothing changes here by waiting: it needs money, or somebody else."""
    return AnswerError("quota", f"Your {name} credit is used up.", "Add credit there, or switch to another model.")


def used_up(name: str, wait: float = 0) -> AnswerError:
    back = f"You get new ones in {_span(wait)}." if wait else "You get new ones tomorrow."
    return AnswerError("daily", f"Your {name} answers for today are used up.", f"{back} Until then, switch to another model.")


def from_status(name: str, status: int, detail: str = "", wait: float = 0) -> AnswerError:
    """Turn an HTTP status, and what the provider said with it, into the matching problem."""
    lowered = detail.lower()

    def said(*words: str) -> bool:
        return any(word in lowered for word in words)

    if status == 402 or said(*_SPENT) or (status == 401 and said("quota_exceeded")):
        return spent(name)
    if status == 400 and said("workspace"):
        return AnswerError("bad_key", f"This {name} key belongs to a whole organization.",
                           "Create one for a single workspace, and paste that.")
    if status == 403 and said("country, region", "in your region", "in your country", "your location"):
        return AnswerError("region", f"{name} is not offered where you are.", "Switch to another model.")
    if status == 403 and said("moderation", "content_policy", "flagged", "refusal"):
        return blocked(name)
    if status in (401, 403) or (status == 400 and said("api key")):
        return AnswerError("bad_key", f"{name} did not accept your key.",
                           "Copy it again, or create a new one.")
    if status == 404 or said("decommissioned", "model_not_found"):
        return AnswerError("model_gone", f"{name} no longer offers this model.", "Choose another one.")
    if status == 429 and not said("slow_down"):
        if said(*_DAILY) or wait > 1800:
            return used_up(name, wait)
        return AnswerError("limit", f"That was too much for {name} in one minute.",
                           f"Ask again in {_span(wait)}, or switch to another model." if wait
                           else "Wait a minute, or switch to another model.")
    if status == 413 or said(*_TOO_LONG):
        return AnswerError("too_big", "That was too much to send at once.",
                           "Use fewer words, or a smaller part of the screen.")
    if status in (429, 529) or said(*_BUSY):
        return AnswerError("busy", f"{name} is very busy right now.", "Ask again in a moment, or switch to another model.")
    if status in (408, 504):
        return timeout(name)
    if status >= 500:
        return AnswerError("server", f"{name} is having problems.",
                           "Ask again in a moment, or switch to another model.")
    return AnswerError("rejected", f"{name} could not handle this request ({status}).", "Switch to another model.")
