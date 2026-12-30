"""Speech to text, on this computer."""

from __future__ import annotations

import os
import re
import sys
import threading
import types

import numpy as np

from dash_app.engine.catalog import SPEECH
from dash_app.engine.download import damaged, drop_broken, trusted

_HINT = ("A technical interview about hash tables, binary search trees, mutexes, semaphores, "
         "TCP and UDP, SQL joins and indexes, React hooks, closures, async await, Kubernetes, "
         "PostgreSQL, Redis, CI/CD and system design.")

# Phrases the recogniser is known to mishear, only where the mistake is unmistakable.
_FIXES = [(re.compile(rf"\b{wrong}\b", re.IGNORECASE), right) for wrong, right in (
    ("stack and a cube", "stack and a queue"), ("stack and cube", "stack and queue"),
    ("priority cube", "priority queue"), ("mean heap", "min-heap"), ("react books", "React hooks"),
    ("mute ?ex", "mutex"), ("d fs", "DFS"), ("b fs", "BFS"), ("t c p", "TCP"), ("u d p", "UDP"),
    ("post ?gress(?: sequel)?", "PostgreSQL"), ("cooper netties", "Kubernetes"))]

_INVENTED = ("thank you for watching", "thanks for watching", "subtitles by", "[blank_audio]",
             "[music]", "(upbeat music)", "please subscribe")
_FILLER = {"um", "uh", "hmm", "hm", "ah", "er", "mm", "mhm", "huh", "oh", "okay", "ok", "right",
           "sure", "alright", "yeah", "yep", "you", "bye", "so", "and"}


def _without_media_library() -> None:
    """The recogniser imports a media decoder it only needs for files.

    Dash passes raw audio, so an empty module stands in and the decoder, with its
    separate licence, is not shipped.
    """
    if "av" not in sys.modules:
        sys.modules["av"] = types.ModuleType("av")


def tidy(text: str) -> str:
    """Clean one transcript. Returns "" when it holds nothing worth using."""
    text = " ".join(text.split())
    if text.lower().startswith(_INVENTED):
        return ""
    for wrong, right in _FIXES:
        text = wrong.sub(right, text)
    words = re.findall(r"[a-z0-9']+", text.lower())
    if not words or all(word in _FILLER for word in words):
        return ""
    if len(words) >= 12 and len(set(words)) / len(words) < 0.38:
        return ""  # the recogniser got stuck in a loop
    return text


class Transcriber:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model = None
        self._loaded = ""
        self.hint = ""  # a sentence with the names to expect here

    def load(self, model_id: str) -> None:
        with self._lock:
            if self._loaded == model_id:
                return
            if not trusted(SPEECH[model_id]):
                raise damaged()
            _without_media_library()
            from faster_whisper import WhisperModel

            threads = max(2, min(6, (os.cpu_count() or 4) // 2))
            try:
                self._model = WhisperModel(str(SPEECH[model_id].folder), device="cpu",
                                           compute_type="int8", cpu_threads=threads)
            except Exception as error:
                drop_broken([SPEECH[model_id]])
                raise damaged() from error
            self._loaded = model_id

    def text(self, audio: np.ndarray, strictness: int = 50) -> str:
        """`strictness` (0 to 100) is how readily doubtful speech is thrown away."""
        level = float(np.sqrt(np.mean(np.square(audio, dtype=np.float64))))
        if level < 1e-5:
            return ""
        # A person's own words help far more than a sentence about something else in front of them.
        hint = self.hint or _HINT
        audio = np.clip(audio * min(10.0, max(0.1, 0.08 / level)), -1, 1).astype(np.float32)
        with self._lock:
            segments, _info = self._model.transcribe(
                audio, language="en", beam_size=1, temperature=0.0, initial_prompt=hint,
                condition_on_previous_text=False, without_timestamps=True)
            most_silence = 0.9 - 0.6 * strictness / 100
            least_sure = -1.5 + strictness / 100
            kept = [s.text.strip() for s in segments
                    if s.no_speech_prob <= most_silence and s.avg_logprob >= least_sure]
        return tidy(" ".join(kept))
