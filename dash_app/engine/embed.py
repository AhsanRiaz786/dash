"""Sentence and word vectors from the MiniLM model, without torch."""

from __future__ import annotations

import threading
from typing import List, Sequence, Tuple

import numpy as np

from dash_app.engine.catalog import UNDERSTANDING
from dash_app.engine.download import damaged, drop_broken, trusted

_MAX_TOKENS = 256
_BATCH = 16


class Embedder:
    """Loads on first use and is safe to share between threads."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._session = None
        self._tokenizer = None

    def load(self) -> None:
        with self._lock:
            if self._session is not None:
                return
            import onnxruntime
            from tokenizers import Tokenizer

            if not trusted(UNDERSTANDING):
                raise damaged()
            folder = UNDERSTANDING.folder
            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = 2  # leave room for speech recognition
            options.log_severity_level = 3
            try:
                tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
                tokenizer.enable_truncation(_MAX_TOKENS)
                tokenizer.enable_padding()
                session = onnxruntime.InferenceSession(
                    str(folder / "model.onnx"), options, providers=["CPUExecutionProvider"])
            except Exception as error:
                drop_broken([UNDERSTANDING])
                raise damaged() from error
            self._tokenizer, self._session = tokenizer, session

    def tokens(self, texts: Sequence[str]) -> Tuple[np.ndarray, np.ndarray]:
        """Per-token vectors and the mask that marks real tokens."""
        self.load()
        encoded = self._tokenizer.encode_batch(list(texts))
        ids = np.array([item.ids for item in encoded], dtype=np.int64)
        mask = np.array([item.attention_mask for item in encoded], dtype=np.int64)
        hidden = self._session.run(None, {
            "input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)})[0]
        return hidden, mask

    def sentences(self, texts: Sequence[str]) -> np.ndarray:
        """One unit-length vector per text."""
        rows: List[np.ndarray] = []
        for start in range(0, len(texts), _BATCH):
            hidden, mask = self.tokens(texts[start:start + _BATCH])
            weight = mask[..., None].astype(np.float32)
            mean = (hidden * weight).sum(axis=1) / np.maximum(weight.sum(axis=1), 1e-9)
            rows.append(mean / np.maximum(np.linalg.norm(mean, axis=1, keepdims=True), 1e-9))
        return np.concatenate(rows).astype(np.float32) if rows else np.zeros((0, 384), np.float32)
