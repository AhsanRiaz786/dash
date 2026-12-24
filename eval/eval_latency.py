"""How long does Dash think before it asks a provider?

Times the question check and the document search on this computer.

    python eval/eval_latency.py --models "<Dash data folder>/models"
"""

import argparse
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

QUESTIONS = [
    "What is the difference between a stack and a queue?",
    "Explain how a hash table works and what happens during a collision.",
    "What is dynamic programming and when would you use it?",
    "How does TCP ensure reliable delivery of packets?",
    "What is the time complexity of quicksort in the average case?",
]


def timed(work, *values) -> float:
    start = time.perf_counter()
    work(*values)
    return (time.perf_counter() - start) * 1000


def row(name: str, times: List[float]) -> None:
    print(f"{name:<22}{statistics.median(times):>8.1f} ms   slowest {max(times):.1f} ms")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", required=True, help="folder with the downloaded models")
    os.environ["DASH_MODELS"] = parser.parse_args().models
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        os.environ["DASH_HOME"] = home
        from dash_app.engine.embed import Embedder
        from dash_app.engine.library import Library
        from dash_app.engine.question import QuestionClassifier

        embedder = Embedder()
        classifier, library = QuestionClassifier(embedder), Library(embedder)
        for note in (ROOT / "data" / "notes").glob("*.md"):
            library.add(note, "notes")
        classifier.classify("Warm up")
        library.search("Warm up", 3)
        row("Is it a question?", [timed(classifier.classify, one) for one in QUESTIONS])
        row("Search the documents", [timed(library.search, one, 3) for one in QUESTIONS])


if __name__ == "__main__":
    main()
