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


_place = None


def pytest_configure(config):
    """All folders of the tests lie in one of their own. It goes at the end, whatever came out of them."""
    global _place
    if not config.option.basetemp and not hasattr(config, "workerinput"):
        from throwaway import throwaway

        _place = throwaway("tests")
        config.option.basetemp = _place.__enter__() / "all"


def pytest_unconfigure(config):
    if _place:
        _place.__exit__(None, None, None)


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
            raise PasswordDeleteError("missing") from OSError(-25300, "Item not found")


@pytest.fixture(autouse=True)
def private_home(tmp_path, monkeypatch):
    monkeypatch.setenv("DASH_HOME", str(tmp_path / "home"))
    before = keyring.get_keyring()
    keyring.set_keyring(MemoryKeyring())
    yield tmp_path / "home"
    keyring.set_keyring(before)


@pytest.fixture(autouse=True)
def played(monkeypatch):
    """The names of the sounds Dash would have made. Tests are silent."""
    from dash_app.system import desktop

    names = []
    monkeypatch.setattr(desktop, "play", lambda file: names.append(Path(file).stem))
    return names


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

    for rule in ("nearby", "at_home"):  # so that they are put back afterwards
        monkeypatch.setattr(answers, rule, getattr(answers, rule))
    mock_provider.play_companies()

    values = Settings()
    values.update({"groq.url": f"{provider}/openai/v1", "gemini.url": f"{provider}/v1beta",
                   "ollama.url": provider})
    return values


@pytest.fixture(autouse=True)
def moves(monkeypatch):
    """Says whether this computer wants movement. Machines without a screen often do not, so it is never left to them."""
    from dash_app.system import desktop

    def say(yes):
        monkeypatch.setattr(desktop, "reduce_motion", lambda: not yes)

    say(True)
    return say


@pytest.fixture(autouse=True)
def no_real_reports(monkeypatch):
    """Dash asks about crash reports as it does for everybody, but a test can never send one out."""
    from dash_app.core import reports

    monkeypatch.setattr(reports, "ADDRESS", "https://test@127.0.0.1/1")
