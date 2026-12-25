"""Opens Dash with sample data and a stand-in provider: no real key, nothing saved on your computer.

    python tools/demo.py                 # the app, ready to use
    python tools/demo.py --welcome       # from the first start; paste the key mock-good-key
    python tools/demo.py --news          # with the release cards
    python tools/demo.py --dark --models C:/path/to/models

Everything lives in a throwaway folder. The next demo clears it away.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]

HISTORY = [
    ("typed", "How do I explain a gap in my résumé?",
     "Say it in one sentence, say what you did with the time, and move to why this job fits now."),
    ("practice", "Tell me about a time you turned an unhappy customer around.",
     "**Worked:** you listened first and named the result. **Change:** say it in under a minute."),
    ("voice", "Why did the release move to Thursday?",
     "The payment sandbox changes on Wednesday. Thursday gives **one full day** of tests."),
]


def _models(home: Path, source: str) -> None:
    """Use speech files that are already here, without a second copy."""
    for file in Path(source).rglob("*"):
        if file.is_file():
            target = home / "models" / file.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(file, target)
            except OSError:
                shutil.copy2(file, target)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--welcome", action="store_true", help="begin with the first start")
    parser.add_argument("--news", action="store_true", help="begin with the release cards")
    parser.add_argument("--dark", action="store_true")
    parser.add_argument("--theme", default="", help="light, dark, signature, cute or festive")
    parser.add_argument("--models", default="", help="folder that already holds the speech files")
    options = parser.parse_args()
    sys.argv = sys.argv[:1]
    for old in Path(tempfile.gettempdir()).glob("dash-demo-*"):
        shutil.rmtree(old, ignore_errors=True)  # one that still runs keeps its files
    home = Path(tempfile.mkdtemp(prefix="dash-demo-"))
    os.environ["DASH_HOME"] = str(home)

    import keyring
    import mock_provider
    from conftest import MemoryKeyring
    keyring.set_keyring(MemoryKeyring())  # keys live in memory only
    mock_provider.play_companies()
    server = mock_provider.serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"

    from dash_app.core import keys
    keys.use_native_store = lambda: None
    from dash_app.core.settings import Settings
    from dash_app.engine.history import History
    settings = Settings()
    settings.update({"groq.url": f"{url}/openai/v1", "gemini.url": f"{url}/v1beta", "ollama.url": url,
                     "app.theme": options.theme or ("dark" if options.dark else "light")})
    if options.models:
        _models(home, options.models)
    if not options.welcome:
        settings.update({"app.welcomed": True, "app.guided": True,
                         "app.seen_edition": "" if options.news else "desktop"})
        keys.put("groq", "mock-good-key")
        history = History()
        for source, question, answer in HISTORY:
            history.add(source, question, answer, "Groq", 0.9)

    from dash_app.ui.shell import main as start
    try:
        return start()
    finally:
        server.shutdown()


if __name__ == "__main__":
    sys.exit(main())
