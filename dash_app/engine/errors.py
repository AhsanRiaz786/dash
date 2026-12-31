"""What can go wrong when asking for an answer, in words a person can act on."""

from __future__ import annotations


class AnswerError(RuntimeError):
    """`kind` drives the interface; `message` and `fix` are shown as they are."""

    def __init__(self, kind: str, message: str, fix: str = "") -> None:
        super().__init__(message)
        self.kind = kind
        self.message = message
        self.fix = fix


def no_key(name: str) -> AnswerError:
    return AnswerError("no_key", f"There is no {name} key yet.", "Add one in Settings, AI account.")


def no_model(name: str) -> AnswerError:
    return AnswerError("no_model", f"Dash does not know which model {name} should use.",
                       "Pick one in Settings, AI account.")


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
                       "Try again, or pick a faster model in Settings, AI account.")


def halted(name: str) -> AnswerError:
    return AnswerError("timeout", f"{name} stopped in the middle of the answer.", "Ask again.")


def empty(name: str) -> AnswerError:
    return AnswerError("empty", f"{name} sent back an empty answer.", "Ask again.")


def odd(name: str) -> AnswerError:
    return AnswerError("empty", f"{name} sent back something Dash can't read.",
                       "Ask again, or pick another model in Settings, AI account.")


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


def from_status(name: str, status: int, detail: str = "") -> AnswerError:
    """Turn an HTTP status into the matching problem."""
    lowered = detail.lower()
    if status in (401, 403) or (status == 400 and "api key" in lowered):
        return AnswerError("bad_key", f"{name} did not accept your key.",
                           "Copy it again, or create a new one.")
    if status == 404 or "decommissioned" in lowered or "model_not_found" in lowered:
        return AnswerError("model_gone", f"{name} no longer offers this model.",
                           "Pick another one in Settings, AI account.")
    if status == 429:
        return AnswerError("limit", f"You have reached your {name} limit for now.",
                           "Wait a minute, or switch provider.")
    if status == 413:
        return AnswerError("too_big", "That was too much to send at once.",
                           "Use fewer words, or a smaller part of the screen.")
    if status >= 500:
        return AnswerError("server", f"{name} is having problems.",
                           "Try again in a moment, or switch provider.")
    return AnswerError("rejected", f"{name} could not handle this request ({status}).",
                       "Try another model in Settings, AI account.")
