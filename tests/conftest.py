"""Every test gets its own data folder and an in-memory key store."""

import sys
import threading
from pathlib import Path

import keyring
import pytest
from keyring.backend import KeyringBackend
from keyring.errors import PasswordDeleteError

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]


class MemoryKeyring(KeyringBackend):
    priority = 1

    def __init__(self):
        super().__init__()
        self.values = {}

    def get_password(self, service, username):
        return self.values.get((service, username))

    def set_password(self, service, username, password):
        self.values[service, username] = password

    def delete_password(self, service, username):
        if self.values.pop((service, username), None) is None:
            raise PasswordDeleteError("missing")


@pytest.fixture(autouse=True)
def private_home(tmp_path, monkeypatch):
    monkeypatch.setenv("DASH_HOME", str(tmp_path / "home"))
    before = keyring.get_keyring()
    keyring.set_keyring(MemoryKeyring())
    yield tmp_path / "home"
    keyring.set_keyring(before)


@pytest.fixture
def provider():
    """A running mock provider. Gives its base address."""
    import mock_provider

    mock_provider.Handler.pace = 0
    mock_provider.Handler.requests.clear()
    server = mock_provider.serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture
def settings(provider, monkeypatch):
    import mock_provider
    from dash_app.core.settings import Settings
    from dash_app.engine import answers

    monkeypatch.setattr(answers, "nearby", answers.nearby)  # so that it is put back afterwards
    mock_provider.play_companies()

    values = Settings()
    values.update({"groq.url": f"{provider}/openai/v1", "gemini.url": f"{provider}/v1beta",
                   "ollama.url": provider})
    return values
