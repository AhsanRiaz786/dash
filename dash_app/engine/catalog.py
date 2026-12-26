"""The model files Dash downloads once, pinned to exact versions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Tuple

from dash_app.core import paths


@dataclass(frozen=True)
class ModelFile:
    path: str        # path inside the repository
    size: int
    sha256: str      # what arrives is compared with it before anything reads it


@dataclass(frozen=True)
class Model:
    id: str
    label: str
    detail: str
    repo: str
    revision: str
    files: Tuple[ModelFile, ...]

    @property
    def size(self) -> int:
        return sum(item.size for item in self.files)

    @property
    def folder(self) -> Path:
        return paths.models_dir() / self.id

    @property
    def ready(self) -> bool:
        """All files are present at their full size."""
        return all((self.folder / Path(item.path).name).is_file()
                   and (self.folder / Path(item.path).name).stat().st_size == item.size
                   for item in self.files)

    @property
    def arrived(self) -> int:
        """How many bytes of it are on this computer already, whole files or parts."""
        out = 0
        for item in self.files:
            whole = self.folder / Path(item.path).name
            for file in (whole, whole.with_name(whole.name + ".part")):
                if file.is_file():
                    out += min(item.size, file.stat().st_size)
                    break
        return out


def _speech(name: str, label: str, detail: str, revision: str,
            size: int, sha256: str, config: int, config_sha256: str) -> Model:
    return Model(name, label, detail, f"Systran/faster-whisper-{name}", revision, (
        ModelFile("config.json", config, config_sha256),
        ModelFile("tokenizer.json", 2_128_466,
                  "929c5252409436dce1b38a75d1abbcb5e132d170d8e324e4e04ed915fa2d22df"),
        ModelFile("vocabulary.txt", 422_309,
                  "ff77588746d3a2595d32ab5b69ffd7b95ce2441ac57533cb66fc3eb575a115cf"),
        ModelFile("model.bin", size, sha256),
    ))


SPEECH = {model.id: model for model in (
    _speech("tiny.en", "Fast", "For older computers. More mistakes with technical words.",
            "0d3d19a32d3338f10357c0889762bd8d64bbdeba", 75_537_502,
            "1a5afae06a4db91c975c9a9d78be5cc110ee4ea022ad57d55492e4550e936b2a", 2317,
            "14b1b421a90349bc551b881461426b561a874049cb9e4c4864f2ca384f6a7cc5"),
    _speech("base.en", "Balanced", "The best mix of speed and accuracy for most computers.",
            "3d3d5dee26484f91867d81cb899cfcf72b96be6c", 145_216_508,
            "2a166925539a16005f14ff328359f9b9adb9dc4fb631bb3b227526862e93e2ef", 2227,
            "f3bc3821e9fc76a27bae538e11ae5b677dcdd352b4600429ce7951d398569aeb"),
    _speech("small.en", "Accurate", "Fewest mistakes. Needs a recent processor.",
            "d1d751a5f8271d482d14ca55d9e2deeebbae577f", 483_545_366,
            "62b2a45b05ee59acb4a5341b33ee35e041395d378d418a18acfe4c9e768ee37a", 2657,
            "666a9605530ac1f61fa8177f3702b4dacec9966749e42610839fcc32661d5fae"),
)}

UNDERSTANDING = Model(
    "minilm", "Understanding", "Tells questions from chatter and searches your documents.",
    "sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41", (
        ModelFile("tokenizer.json", 466_247,
                  "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"),
        ModelFile("onnx/model.onnx", 90_405_214,
                  "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"),
    ))


def needed(speech_id: str) -> Tuple[Model, ...]:
    """Models that must be on disk before Dash can listen."""
    return (UNDERSTANDING, SPEECH[speech_id])
