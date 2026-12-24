"""How often does the right passage come back?

Indexes data/notes into a throwaway folder, asks 20 questions and checks that the
expected word appears in one of the three passages found.

    python eval/eval_retrieval.py --models "<Dash data folder>/models"
"""

import argparse
import os
import sys
import tempfile
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TEST_CASES: List[Tuple[str, str]] = [
    ("What is a binary search tree?",                   "node"),
    ("How does TCP handle packet loss?",                 "retransmit"),
    ("Explain how a hash table works.",                  "hash"),
    ("What is the time complexity of binary search?",    "log"),
    ("What is a deadlock in operating systems?",         "deadlock"),
    ("How does garbage collection work in Python?",      "memory"),
    ("Explain the difference between SQL and NoSQL.",    "database"),
    ("What is dynamic programming?",                     "subproblem"),
    ("How does merge sort work?",                        "merge"),
    ("What is the CAP theorem?",                         "consistency"),
    ("What is polymorphism in OOP?",                     "method"),
    ("How does HTTPS work?",                             "encrypt"),
    ("What is a semaphore?",                             "thread"),
    ("Explain how virtual memory works.",                "page"),
    ("What is load balancing?",                          "server"),
    ("What is a closure in JavaScript?",                 "scope"),
    ("What is database normalization?",                  "normal"),
    ("How does a heap work?",                            "heap"),
    ("What is the singleton design pattern?",            "instance"),
    ("Explain the producer-consumer problem.",           "buffer"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", help="folder with the downloaded models")
    arguments = parser.parse_args()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as home:
        os.environ["DASH_HOME"] = home
        if arguments.models:
            Path(home).mkdir(exist_ok=True)
            os.environ["DASH_MODELS"] = arguments.models
        from dash_app.engine.embed import Embedder
        from dash_app.engine.library import Library

        library = Library(Embedder())
        for note in sorted((ROOT / "data" / "notes").glob("*.*")):
            if note.suffix in (".txt", ".md"):
                library.add(note, "notes")
        hits = 0
        for question, word in TEST_CASES:
            found = word in " ".join(library.search(question, 3)).lower()
            hits += found
            print(f"{'hit ' if found else 'miss'}  {question}  ({word})")
        print(f"\n{hits} of {len(TEST_CASES)} questions found their passage")


if __name__ == "__main__":
    main()
