"""Turn whatever a sound card delivers into 16 kHz mono blocks."""

from __future__ import annotations

import numpy as np

RATE = 16_000
BLOCK = 512  # 32 ms, the size the speech detector expects


class Converter:
    """Mixes to mono, filters, resamples and cuts into blocks, keeping state between calls."""

    def __init__(self, rate: int, channels: int) -> None:
        self._channels = max(1, channels)
        self._step = rate / RATE
        self._position = 0.0
        self._tail = np.zeros(0, np.float32)
        self._ready = np.zeros(0, np.float32)
        self._filter = self._low_pass(rate) if rate > RATE else None
        size = len(self._filter) - 1 if self._filter is not None else 0
        self._history = np.zeros(size, np.float32)

    @staticmethod
    def _low_pass(rate: int, taps: int = 63) -> np.ndarray:
        """Removes sound above 7.2 kHz, which would otherwise fold back as noise."""
        n = np.arange(taps) - (taps - 1) / 2
        kernel = np.sinc(2 * 7_200 / rate * n) * np.hamming(taps)
        return (kernel / kernel.sum()).astype(np.float32)

    def feed(self, samples: np.ndarray) -> list:
        """Accepts interleaved or (frames, channels) float samples; returns full blocks."""
        x = np.asarray(samples, np.float32)
        if x.ndim == 1 and self._channels > 1:
            x = x[: len(x) - len(x) % self._channels].reshape(-1, self._channels)
        if x.ndim == 2:
            x = x.mean(axis=1)
        if self._filter is not None and len(x):
            joined = np.concatenate([self._history, x])
            self._history = joined[-len(self._history):]
            x = np.convolve(joined, self._filter, mode="valid").astype(np.float32)
        if self._step != 1.0:
            x = self._resample(x)
        self._ready = np.concatenate([self._ready, x])
        count = len(self._ready) // BLOCK
        blocks = [self._ready[i * BLOCK:(i + 1) * BLOCK].copy() for i in range(count)]
        self._ready = self._ready[count * BLOCK:]
        return blocks

    def _resample(self, x: np.ndarray) -> np.ndarray:
        x = np.concatenate([self._tail, x])
        if len(x) < 2:
            self._tail = x
            return np.zeros(0, np.float32)
        at = np.arange(self._position, len(x) - 1, self._step)
        out = np.interp(at, np.arange(len(x)), x).astype(np.float32)
        following = (at[-1] + self._step) if len(at) else self._position
        keep = min(int(following), len(x) - 1)
        self._tail, self._position = x[keep:], following - keep
        return out


def loudness(block: np.ndarray) -> float:
    """Level from 0 to 1 for a meter, on a scale that matches what people hear."""
    rms = float(np.sqrt(np.mean(np.square(block, dtype=np.float64)))) if len(block) else 0.0
    decibels = 20 * np.log10(max(rms, 1e-6))
    return float(np.clip((decibels + 55) / 45, 0.0, 1.0))
