"""Decide whether a transcript is a question worth answering.

Runs the trained two-way recurrent network with numpy. One utterance takes a
few milliseconds, so torch is not needed at run time.
"""

from __future__ import annotations

import re
from typing import Dict, Tuple

import numpy as np

from dash_app.core import paths
from dash_app.engine import meeting
from dash_app.engine.embed import Embedder

TECHNICAL = "technical_question"
PERSONAL = "personal_behavioral"
NOISE = "noise"
_ASKS = re.compile(
    r"\?\s*$|(^|[.!,]\s+)(so |and |okay |ok |well |now |then )*(what|why|how|when|where|who|which|whose|can you|could you|would you|will you|"
    r"do you|did you|have you|are you|is there|are there|tell (me|us)|explain|describe|walk (me|us)|give (me|us)|show (me|us)|"
    r"talk (me|us)|compare|define)\b", re.IGNORECASE)


def looks_like_one(text: str) -> bool:
    """By its words alone, for as long as the files that know better are not here."""
    return len(text.split()) > 2 and bool(_ASKS.search(text))


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _direction(x: np.ndarray, w: Dict[str, np.ndarray], suffix: str) -> np.ndarray:
    """One LSTM layer in one direction. `x` is (time, features)."""
    size = w[f"lstm.weight_hh_{suffix}"].shape[1]
    h, c = np.zeros(size, np.float32), np.zeros(size, np.float32)
    projected = x @ w[f"lstm.weight_ih_{suffix}"].T + w[f"lstm.bias_ih_{suffix}"]
    recurrent, bias = w[f"lstm.weight_hh_{suffix}"].T, w[f"lstm.bias_hh_{suffix}"]
    out = np.empty((len(x), size), np.float32)
    for step, row in enumerate(projected):
        i, f, g, o = np.split(row + h @ recurrent + bias, 4)
        c = _sigmoid(f) * c + _sigmoid(i) * np.tanh(g)
        h = _sigmoid(o) * np.tanh(c)
        out[step] = h
    return out


class QuestionClassifier:
    def __init__(self, embedder: Embedder) -> None:
        self._embedder = embedder
        self._talk = meeting.SmallTalk(embedder)
        self.meetings = True  # also ordinary questions, which the network never learned
        with np.load(paths.asset("models", "question.npz")) as saved:
            self._names = [str(name) for name in saved["class_names"]]
            self._w = {k: saved[k].astype(np.float32) for k in saved.files if k != "class_names"}

    def _logits(self, x: np.ndarray) -> np.ndarray:
        w = self._w
        for layer in ("l0", "l1"):
            forward = _direction(x, w, layer)
            backward = _direction(x[::-1], w, f"{layer}_reverse")[::-1]
            x = np.concatenate([forward, backward], axis=1)
        scores = np.tanh(x @ w["attn_proj.0.weight"].T + w["attn_proj.0.bias"])
        scores = (scores @ w["attn_proj.2.weight"].T)[:, 0]
        weights = np.exp(scores - scores.max())
        context = (x * (weights / weights.sum())[:, None]).sum(axis=0)
        context = (context - context.mean()) / np.sqrt(context.var() + 1e-5)
        context = context * w["norm.weight"] + w["norm.bias"]
        hidden = np.maximum(context @ w["classifier.0.weight"].T + w["classifier.0.bias"], 0)
        return hidden @ w["classifier.3.weight"].T + w["classifier.3.bias"]

    def classify(self, text: str) -> Tuple[str, float]:
        """Returns the label and how sure Dash is, from 0 to 100."""
        label, sure = self._learned(text)
        if label != NOISE and len(text.split()) < 9 and self._talk.is_it(text):
            return NOISE, meeting.SURE
        if self.meetings and (label == NOISE or sure < meeting.SURE) and meeting.asked(text, self._talk):
            return TECHNICAL if label == NOISE else label, meeting.SURE
        return label, sure

    def _learned(self, text: str) -> Tuple[str, float]:
        """What the network says."""
        hidden, mask = self._embedder.tokens([text])
        logits = self._logits(hidden[0][mask[0].astype(bool)])
        odds = np.exp(logits - logits.max())
        odds /= odds.sum()
        best = int(odds.argmax())
        return self._names[best], float(odds[best] * 100)
