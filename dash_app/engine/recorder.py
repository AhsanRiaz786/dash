"""Record from a source while someone speaks. Nothing is written to disk."""

from __future__ import annotations

import threading
from typing import Callable, List

import numpy as np

from dash_app.engine.sound import RATE, loudness
from dash_app.engine.sources import Source

LONGEST_MINUTES = 10


class Recorder:
    def __init__(self) -> None:
        self._source: "Source | None" = None
        self._blocks: List[np.ndarray] = []
        self._lock = threading.Lock()
        self.full = False  # the longest recording is reached and nothing more is kept

    @property
    def on(self) -> bool:
        return self._source is not None

    def start(self, source: Source, on_level: Callable[[float], None], keep: bool = True) -> str:
        """Returns the name of the device. With `keep` off it only measures the level."""
        self.stop()
        count, self.full = 0, False

        def received(block: np.ndarray) -> None:
            nonlocal count
            count += 1
            self.full = keep and count * len(block) >= LONGEST_MINUTES * 60 * RATE
            if keep and not self.full:
                with self._lock:
                    self._blocks.append(block)
            on_level(loudness(block))

        source.start(received)
        self._source = source
        return source.label

    def stop(self) -> np.ndarray:
        source, self._source = self._source, None
        if source is not None:
            source.stop()
        with self._lock:
            blocks, self._blocks = self._blocks, []
        return np.concatenate(blocks) if blocks else np.zeros(0, np.float32)
