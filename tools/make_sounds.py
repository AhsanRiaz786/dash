"""Makes the three short sounds of the app: opened, stopped listening, and something is ready.

Run it again after a change: python tools/make_sounds.py"""

import wave
from pathlib import Path

import numpy as np

RATE = 32000
OUT = Path(__file__).resolve().parents[1] / "dash_app/assets/sounds"


def note(sheet: np.ndarray, at: float, start: float, end: float, long: float, loud: float, corner: float = 0.0) -> None:
    """One struck tone that may slide. `corner` mixes in the harder tone of a dry tap."""
    count, first = int(long * RATE), int(at * RATE)
    time = np.arange(count) / RATE
    phase = 2 * np.pi * np.cumsum(start * (end / start) ** (time / long)) / RATE
    tone = np.sin(phase) * (1 - corner) + 2 / np.pi * np.arcsin(np.sin(phase)) * corner
    shape = np.minimum(1, time / 0.003) * np.exp(-6.2 * time / long)
    sheet[first:first + count] += tone * shape * loud


def tap(sheet, at, pitch, loud=0.2):
    note(sheet, at, pitch, pitch * 0.72, 0.05, loud, 1)
    note(sheet, at, pitch * 2.4, pitch * 1.9, 0.016, loud * 0.3, 1)


def opened(sheet):
    note(sheet, 0, 150, 70, 0.4, 0.3)
    for index, pitch in enumerate((440, 587.3, 740, 880)):
        note(sheet, 0.02 + index * 0.055, pitch, pitch, 0.8, 0.13, 0.4)
    tap(sheet, 0.0, 1500)


def stopped(sheet):
    tap(sheet, 0, 1500, 0.16)
    note(sheet, 0, 587.3, 587.3, 0.35, 0.13, 0.4)
    note(sheet, 0.09, 440, 440, 0.55, 0.13, 0.4)


def ready(sheet):
    tap(sheet, 0, 1900, 0.14)
    for index, pitch in enumerate((587.3, 880, 1174.7)):
        note(sheet, index * 0.075, pitch, pitch, 0.7, 0.13, 0.4)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, draw, long in (("opened", opened, 1.05), ("stopped", stopped, 0.7), ("ready", ready, 0.9)):
        sheet = np.zeros(int(long * RATE) + RATE)
        draw(sheet)
        sheet = sheet[:int(long * RATE)]
        sheet[-800:] *= np.linspace(1, 0, 800)
        sheet *= 0.3 / np.abs(sheet).max()
        with wave.open(str(OUT / f"{name}.wav"), "wb") as file:
            file.setparams((1, 2, RATE, 0, "NONE", ""))
            file.writeframes((sheet * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    main()
