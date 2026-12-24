"""Convert the trained torch models into plain arrays for the app.

The desktop app runs these small networks with numpy, so it does not have to
ship torch, and it never has to unpickle a file. Run after retraining:

    python scripts/export_models.py
"""

import pickle
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dash_app" / "assets" / "models"


def convert(source: str, target: str) -> None:
    with open(ROOT / "models" / source, "rb") as handle:
        saved = pickle.load(handle)
    arrays = {name: tensor.numpy().astype(np.float16)
              for name, tensor in saved["model_state_dict"].items()}
    if "class_names" in saved:
        arrays["class_names"] = np.array(saved["class_names"])
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / target, **arrays)
    print(f"{target}: {(OUT / target).stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    convert("lstm_clf.pkl", "question.npz")
