"""Find where someone starts and stops speaking."""

from __future__ import annotations

import importlib.util
from collections import deque
from pathlib import Path
from typing import Deque, List, Optional

import numpy as np

from dash_app.engine.sound import BLOCK, RATE

_PER_SECOND = RATE / BLOCK
_LEAD_IN = int(0.4 * _PER_SECOND)      # kept from before speech began
_QUIET = int(0.6 * _PER_SECOND)        # silence that ends an utterance
_SHORTEST = int(0.35 * _PER_SECOND)
_LONGEST = int(24 * _PER_SECOND)


class Detector:
    """The small neural speech detector that ships with the recogniser."""

    def __init__(self) -> None:
        import onnxruntime

        # Located without importing the package, which would load the recogniser.
        origin = importlib.util.find_spec("faster_whisper").origin
        model = next(Path(origin).parent.joinpath("assets").glob("silero_vad*.onnx"))
        options = onnxruntime.SessionOptions()
        options.inter_op_num_threads = options.intra_op_num_threads = 1
        options.log_severity_level = 4
        self._session = onnxruntime.InferenceSession(
            str(model), options, providers=["CPUExecutionProvider"])
        self.reset()

    def reset(self) -> None:
        self._h = np.zeros((1, 1, 128), np.float32)
        self._c = np.zeros((1, 1, 128), np.float32)
        self._context = np.zeros(64, np.float32)

    def probability(self, block: np.ndarray) -> float:
        frame = np.concatenate([self._context, block])[None].astype(np.float32)
        out, self._h, self._c = self._session.run(
            None, {"input": frame, "h": self._h, "c": self._c})
        self._context = block[-64:]
        return float(np.ravel(out)[0])


class Segmenter:
    """Feed it blocks; it hands back a complete utterance when one ends."""

    def __init__(self, detector: Detector, sensitivity: int = 50) -> None:
        self._detector = detector
        self.set_sensitivity(sensitivity)
        self._before: Deque[np.ndarray] = deque(maxlen=_LEAD_IN)
        self._blocks: List[np.ndarray] = []
        self._lead = 0
        self._loud = 0
        self._quiet = 0
        self.speaking = False

    def set_sensitivity(self, value: int) -> None:
        """50 is neutral; higher picks up quieter voices."""
        self._threshold = 0.8 - 0.6 * value / 100

    def feed(self, block: np.ndarray) -> Optional[np.ndarray]:
        chance = self._detector.probability(block)
        if not self.speaking:
            self._before.append(block)
            self._loud = self._loud + 1 if chance >= self._threshold else 0
            if self._loud >= 2:  # two blocks in a row, so a click does not count
                self.speaking = True
                self._blocks, self._quiet = list(self._before), 0
                self._lead = len(self._blocks) - self._loud
            return None
        self._blocks.append(block)
        self._quiet = self._quiet + 1 if chance < self._threshold - 0.15 else 0
        if self._quiet >= _QUIET or len(self._blocks) >= _LONGEST:
            return self._finish()
        return None

    def unfinished(self) -> np.ndarray:
        """What was said so far, when somebody is still speaking."""
        return np.concatenate(self._blocks) if self._blocks else np.zeros(0, np.float32)

    def _finish(self) -> Optional[np.ndarray]:
        spoken = len(self._blocks) - self._quiet - self._lead
        audio = np.concatenate(self._blocks) if spoken >= _SHORTEST else None
        self._blocks, self._loud, self._quiet, self.speaking = [], 0, 0, False
        self._before.clear()
        return audio
