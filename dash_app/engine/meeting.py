"""Ordinary questions from a meeting, which the network never learned, told apart from small talk."""

from __future__ import annotations

import re
from typing import Optional

import numpy as np

from dash_app.engine.embed import Embedder

SURE = 90.0
_SMALL_TALK = (
    "Can you hear me?", "Can everyone see my screen?", "Is my microphone working?", "You are on mute.",
    "Could you turn on your camera?", "Can you speak up?", "Sorry, could you repeat that?", "You broke up.",
    "How are you doing today?", "How was your weekend?", "Did you have a nice holiday?", "Nice to meet you.",
    "Shall we get started?", "Should we wait for the others?", "Who else is joining the call?", "Is everyone here?",
    "Any questions so far?", "Does that make sense?", "Is that okay with everybody?", "Anything else to discuss?",
    "Who wants to go first?", "Should I record this?", "Do you want to share your screen?", "Can we take a short break?")
_ALIKE = 0.62   # closer than this to one of them is small talk
_ASKS = re.compile(
    r"^(?:(?:and|so|but|okay|ok|well|now|right|then|also|sorry|hey|um|uh)[, ]+)*(?:[a-z]+, )?"
    r"(?:what|who|whom|whose|when|where|why|which|how|is|are|was|were|do|does|did|has|have|had|can|could|will|would|"
    r"should|shall|may|might)(?:n't|'s|'re|'d|'ll)?\b", re.IGNORECASE)
_SENTENCE = re.compile(r"[^.?!]+[.?!]*")


class SmallTalk:
    def __init__(self, embedder: Embedder) -> None:
        self._embedder = embedder
        self._known: Optional[np.ndarray] = None

    def near(self, text: str) -> float:
        if self._known is None:
            self._known = self._embedder.sentences(list(_SMALL_TALK))
        return float((self._known @ self._embedder.sentences([text])[0]).max())

    def is_it(self, text: str) -> bool:
        return self.near(text) >= _ALIKE


def asked(text: str, talk: SmallTalk) -> bool:
    """The last thing said is a question about something, long enough to have a subject."""
    said = [part.strip() for part in _SENTENCE.findall(text) if part.strip()]
    if not said:
        return False
    last = said[-1]
    # The cheap looks come first.
    return last.endswith("?") and len(last.split()) >= 4 and bool(_ASKS.match(last)) and not talk.is_it(last)
