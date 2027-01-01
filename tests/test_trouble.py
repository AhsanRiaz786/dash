"""When something is in the way: locked and damaged files, lost devices, keys that stay."""

import json
import sqlite3
import threading
import time
import zipfile

import numpy as np
import pytest

from dash_app.core import address, keys, paths, spec, store
from dash_app.core.settings import Settings, Unreadable
from dash_app.engine import answers, documents, errors, practice, providers, sources
from dash_app.engine import session as session_module
from dash_app.engine.history import History
from dash_app.engine.library import Library
from dash_app.engine.providers import Message, Request
from dash_app.engine.session import Session


@pytest.fixture(autouse=True)
def clean_lists():
    store.damaged.clear()
    store.closed.clear()
    yield
    store.damaged.clear()
    store.closed.clear()


# -- files ------------------------------------------------------------------------------


def test_a_database_that_was_cut_off_is_set_aside_and_a_new_one_works():
    history = History()
    for number in range(400):
        history.add("typed", f"Question {number}", "word " * 60, "groq", 1.0)
    history.close()
    file = paths.database_file()
    file.write_bytes(file.read_bytes()[:int(file.stat().st_size * 0.9)])
    again = History()
    assert store.damaged and not store.closed
    again.add("typed", "Kept", "Yes.", "groq", 1.0)
    again.close()
    assert [entry.question for entry in History().find()] == ["Kept"]


def test_a_busy_database_is_not_mistaken_for_a_damaged_one():
    History().close()
    holder = sqlite3.connect(paths.database_file())
    holder.execute("BEGIN EXCLUSIVE")
    History().close()
    holder.close()
    assert store.closed and not store.damaged and paths.database_file().exists()


def test_nothing_is_called_deleted_while_the_file_still_has_it():
    History().add("typed", "Private", "Yes.", "groq", 1.0)
    holder = sqlite3.connect(paths.database_file())
    holder.execute("BEGIN EXCLUSIVE")
    history = History()  # works in memory, because the file is busy
    history.add("typed", "Later", "Yes.", "groq", 1.0)
    with pytest.raises(sqlite3.Error):
        history.clear()
    holder.close()
    assert len(History().find()) == 1
    history.clear()
    assert history.find() == [] == History().find()


def test_a_damaged_letter_does_not_stop_dash(settings):
    history = History()
    number = history.add("typed", "Kept", "abcdef", "groq", 1.0)
    with history._db:
        history._db.execute("UPDATE answers SET answer=CAST(x'61ff62' AS TEXT) WHERE id=?", (number,))
    assert History().find()[0].answer == "a\ufffdb"
    Session(settings, Library(None), History(), None, lambda *_: None)


def test_own_questions_that_cannot_be_written(monkeypatch):
    own = practice.Own()
    own.add(practice.read_questions("What makes a good soup?"))
    file = paths.own_questions_file()

    def held(self, *_args, **_more):
        raise PermissionError(str(self))

    with monkeypatch.context() as patch:
        patch.setattr(type(file), "replace", held)
        assert own.add(practice.read_questions("What makes a good stew?")) == 1 and own.unsaved
        assert not file.with_suffix(".part").exists()
        patch.setattr(type(file), "unlink", held)
        assert own.clear() is False
    assert file.exists() and own.clear() and not file.exists()


def test_a_settings_file_in_use_is_waited_for_and_never_replaced(monkeypatch):
    Settings().set("profile.about", "A cook.")
    before, tries = paths.settings_file().read_text(encoding="utf-8"), []
    read = type(paths.settings_file()).read_text

    def busy(self, *args, **more):
        if self.name == "settings.json" and len(tries) < busy.times:
            tries.append(1)
            raise PermissionError("in use")
        return read(self, *args, **more)

    monkeypatch.setattr(type(paths.settings_file()), "read_text", busy)
    monkeypatch.setattr("dash_app.core.settings.time.sleep", lambda _s: None)
    busy.times = 3
    assert Settings().get("profile.about") == "A cook."
    tries.clear()
    busy.times = 99
    with pytest.raises(Unreadable):
        Settings()
    busy.times = 0
    assert paths.settings_file().read_text(encoding="utf-8") == before and not store.damaged


def test_a_setting_that_cannot_be_saved_still_counts_and_is_saved_later(monkeypatch):
    values, told, heard = Settings(), [], []
    values.on_unsaved = lambda: told.append(1)
    values.on_change(lambda key, value: heard.append((key, value)))
    write = values._write

    def refuse():
        raise PermissionError("read-only")

    values._write = refuse
    values.set("history.save", False)
    values.set("overlay.seconds", 20)
    assert values.get("history.save") is False and heard[0] == ("history.save", False)
    assert told == [1] and values.unsaved
    values._write = write
    values.flush()
    assert not values.unsaved
    assert json.loads(paths.settings_file().read_text(encoding="utf-8"))["history.save"] is False


# -- keys -------------------------------------------------------------------------------


def test_a_key_that_stays_is_never_called_removed(monkeypatch):
    keys.put("groq", "mock-good-key")
    store_ = keys.keyring.get_keyring()

    def refuse(_service, _name):
        raise keys.PasswordDeleteError("not allowed")

    monkeypatch.setattr(store_, "delete_password", refuse)
    with pytest.raises(keys.KeyStoreError) as error:
        keys.remove("groq")
    assert error.value.message and error.value.fix
    keys.remove("gemini")  # nothing was stored, so nothing is wrong


class Counting:
    """The store of the tests, on a Mac, with a list of what was read from it."""

    def __init__(self, monkeypatch):
        self.store, self.read = keys.keyring.get_keyring(), []
        before = self.store.get_password
        monkeypatch.setattr(keys, "together", lambda: True)
        monkeypatch.setattr(self.store, "get_password", lambda service, name: (self.read.append(name), before(service, name))[1])
        keys.afresh()


def test_a_mac_is_asked_for_the_keys_only_once(monkeypatch):
    mac = Counting(monkeypatch)
    keys.put("groq", "mock-good-key", "api.groq.com")
    keys.put("gemini", "mock-other-key")
    assert {name for _service, name in mac.store.values} == {keys.TOGETHER}
    keys.afresh()  # Dash starts again
    mac.read.clear()
    for _ in range(3):
        assert keys.get("groq") == "mock-good-key" and keys.owner("groq") == "api.groq.com" and keys.hint("gemini") == "•••• -key"
        assert keys.get("claude") == ""
    assert mac.read == [keys.TOGETHER]
    keys.remove("groq")
    keys.remove("gemini")
    assert not mac.store.values and mac.read == [keys.TOGETHER]


def test_keys_of_an_older_version_move_into_the_one_entry(monkeypatch):
    keys.put("groq", "mock-good-key", "api.groq.com")
    keys.put("claude", "mock-other-key")
    mac = Counting(monkeypatch)
    assert keys.get("groq") == "mock-good-key" and keys.owner("groq") == "api.groq.com" and keys.get("claude") == "mock-other-key"
    assert {name for _service, name in mac.store.values} == {keys.TOGETHER}
    keys.afresh()
    assert keys.get("claude") == "mock-other-key"


def test_the_entry_belongs_to_the_new_version_after_an_update(monkeypatch):
    mac = Counting(monkeypatch)
    keys.put("groq", "mock-good-key")
    monkeypatch.setattr(keys.dash_app, "__version__", "99.0.0")
    keys.afresh()
    assert keys.get("groq") == "mock-good-key" and '"by": "99.0.0"' in mac.store.values[keys._service(), keys.TOGETHER]


def test_a_no_on_a_mac_is_not_asked_again_until_a_key_is_saved(monkeypatch):
    mac = Counting(monkeypatch)
    answer, asked = [OSError("denied")], []

    def store(_service, name):
        asked.append(name)
        if answer:
            raise answer[0]

    monkeypatch.setattr(mac.store, "get_password", store)
    for _ in range(4):
        with pytest.raises(keys.KeyStoreError) as error:
            keys.get("groq")
    assert asked == [keys.TOGETHER] and "Always Allow" in error.value.fix
    answer.clear()
    keys.put("groq", "mock-good-key")
    assert keys.get("groq") == "mock-good-key"


def test_a_locked_key_store_on_linux_is_asked_for_once_and_not_in_front_of_the_window(monkeypatch):
    asked, answer = [], [OSError("the key store stayed locked")]
    store = keys.keyring.get_keyring()
    before = store.get_password

    def read(service, name):
        asked.append(name)
        if answer:
            raise answer[0]
        return before(service, name)

    monkeypatch.setattr(keys, "together", lambda: False)
    monkeypatch.setattr(keys.sys, "platform", "linux")
    monkeypatch.setattr(store, "get_password", read)
    keys.afresh()
    assert keys.unread()    # so the window opens first, and the question comes from a thread of its own
    for _ in range(4):
        with pytest.raises(keys.KeyStoreError) as error:
            keys.get("groq")
    assert len(asked) == 1 and "KWallet" in error.value.fix and not keys.unread()
    answer.clear()
    keys.put("groq", "mock-good-key")
    assert keys.get("groq") == "mock-good-key"


def test_a_damaged_entry_does_not_stand_in_the_way(monkeypatch):
    mac = Counting(monkeypatch)
    for broken in ("nonsense", "[]", '{"keys": 3}', '{"keys": {"groq": []}}'):
        mac.store.values[keys._service(), keys.TOGETHER] = broken
        keys.afresh()
        assert keys.get("groq") == ""
    keys.put("groq", "mock-good-key")
    keys.afresh()
    assert keys.get("groq") == "mock-good-key"


def test_the_uninstaller_takes_the_one_entry_without_reading_it(monkeypatch):
    mac = Counting(monkeypatch)
    monkeypatch.setattr(keys, "use_native_store", lambda: None)
    keys.put("groq", "mock-good-key")
    mac.read.clear()
    assert keys.forget() == 0 and not mac.store.values and not mac.read


def test_asking_a_dash_that_never_ran_to_close_leaves_nothing(monkeypatch, private_home):
    from dash_app.ui import shell

    monkeypatch.setattr(shell.sys, "argv", ["Dash.exe", "--quit"])
    monkeypatch.setattr(shell.keys, "use_native_store", lambda: None)  # never the real store
    assert shell.main() == 0 and not private_home.exists()


def test_the_uninstaller_can_take_every_key_along(monkeypatch):
    monkeypatch.setattr(keys, "use_native_store", lambda: None)  # never the real store
    for name in keys.NAMES:
        keys.put(name, "mock-good-key")
    assert keys.forget() == 0 and not any(keys.get(name) for name in keys.NAMES)
    assert keys.forget() == 0  # nothing was stored, so nothing is wrong
    keys.put("gemini", "mock-good-key")

    def refuse(_service, _name):
        raise keys.PasswordDeleteError("not allowed")

    monkeypatch.setattr(keys.keyring.get_keyring(), "delete_password", refuse)
    assert keys.forget() == 1


@pytest.mark.parametrize("status, left", [(-25300, 0), (-25244, 1)])
def test_a_mac_that_keeps_the_keys_is_not_called_empty(monkeypatch, status, left):
    monkeypatch.setattr(keys, "use_native_store", lambda: None)
    monkeypatch.setattr(keys, "together", lambda: True)
    keys.put("groq", "mock-good-key")

    def refuse(_service, _name):
        raise keys.PasswordDeleteError("no") from OSError(status, "what the Mac said")

    def asked(_service, _name):
        raise AssertionError("nobody may be asked for a password on the way out")

    monkeypatch.setattr(keys.keyring.get_keyring(), "delete_password", refuse)
    monkeypatch.setattr(keys.keyring.get_keyring(), "get_password", asked)
    assert keys.forget() == left


def test_what_the_key_store_says_reaches_the_person(monkeypatch, settings):
    def broken(_service, _name):
        raise OSError("credential manager is off")

    monkeypatch.setattr(keys.keyring.get_keyring(), "get_password", broken)
    keys.afresh()
    with pytest.raises(keys.KeyStoreError) as error:
        answers.Answerer(settings).ask([Message("user", "Hi")], "voice", lambda _t: None)
    assert "did not let Dash" in error.value.message


# -- answers ----------------------------------------------------------------------------


def streamed(monkeypatch, *events, done=True, on_text=lambda _t: None):
    lines = [f"data: {json.dumps(event)}\n\n".encode() for event in events]
    lines += [b"data: [DONE]\n\n"] if done else []

    class Reply:
        status_code, headers = 200, {}
        __enter__ = lambda self: self
        __exit__ = lambda self, *_: False

    monkeypatch.setattr(providers, "_blocks", lambda _reply: iter(lines))
    monkeypatch.setattr(providers.requests.Session, "post", lambda *_a, **_k: Reply())
    return lambda who="groq": providers.stream(
        Request(who, "http://x/v1", "model", "key"), [Message("user", "Hi")], on_text)


def said(text, reason=None):
    return {"choices": [{"delta": {"content": text}, "finish_reason": reason}]}


def test_an_answer_that_stops_early_is_not_called_finished(monkeypatch):
    assert streamed(monkeypatch, said("All of it."), said("", "stop"))() == "All of it."
    assert streamed(monkeypatch, said("Too lo"), said("", "length"))().endswith(providers.CUT)
    for ask in (streamed(monkeypatch, said("Half an"), done=False),
                streamed(monkeypatch, said("Half an"), {"error": {"message": "overloaded"}})):
        with pytest.raises(errors.AnswerError) as error:
            ask()
        assert "middle of the answer" in error.value.message
    seen = []
    assert streamed(monkeypatch, said("<thi"), said("nk>A plan.</think>\n"), said("Real."), said("", "stop"),
                    on_text=seen.append)() == "Real." == seen[0]
    simple = streamed(monkeypatch, {"choices": [{"delta": {"content": "Plain."}}]}, done=False)
    assert simple("other") == "Plain."  # a small server that never says when it is finished


@pytest.mark.parametrize("address, private", [
    ("http://localhost:1234/v1", True), ("http://127.0.0.1:8080", True), ("http://192.168.1.20/v1", True),
    ("http://studio.local/v1", True), ("nas:8080", True), ("https://api.openai.com/v1", False),
    ("https://nas.fritz.box/v1", True), ("https://100.101.2.3/v1", True), ("https://box.home/v1", True),
    ("https://llm.internal/v1", True), ("https://localhost./v1", True), ("http://my.example.com/v1", True),
    ("api.openai.com/v1", False), ("localhost:1234//v1", True), ("192.168.1.20:1234/v1", True)])
def test_a_server_of_ones_own_never_hands_questions_on(settings, address, private):
    keys.put("groq", "mock-good-key")
    settings.update({"provider": "other", "other.url": address, "other.model": "m"})
    assert answers.stays_here(settings) is private
    assert answers.Answerer(settings)._order() == (["other"] if private else ["other", "groq"])


def test_an_address_gets_the_beginning_that_was_left_out(settings):
    for typed, full in (("localhost:1234/v1", "http://localhost:1234/v1"), ("nas:8080", "http://nas:8080"),
                        ("api.example.com/v1", "https://api.example.com/v1"),
                        ("http://192.168.1.2/v1", "http://192.168.1.2/v1")):
        assert settings.set("other.url", typed) == full
    assert address.here("http://localhost:11434") and not address.here("http://192.168.1.2:11434")


def test_a_refusal_is_named_and_nobody_else_is_asked(monkeypatch, settings):
    with pytest.raises(errors.AnswerError) as error:
        streamed(monkeypatch, said("I can"), said("", "content_filter"))()
    assert error.value.kind == "blocked"
    keys.put("groq", "mock-good-key"), keys.put("gemini", "mock-good-key")
    asked = []

    def refuse(request, *_rest):
        asked.append(request.provider)
        raise errors.blocked("Groq")

    monkeypatch.setattr(providers, "stream", refuse)
    with pytest.raises(errors.AnswerError):
        answers.Answerer(settings).ask([Message("user", "Q")], "text", lambda _t: None)
    assert asked == ["groq"]


# -- documents --------------------------------------------------------------------------


def test_word_headers_moved_text_and_strict_files(tmp_path):
    w = 'xmlns:w="http://purl.oclc.org/ooxml/wordprocessingml/main"'
    line = "<w:p><w:r><w:t>{}</w:t></w:r></w:p>"
    body = (f"<w:moveFrom>{line.format('Ran the kitchen')}</w:moveFrom>" + line.format("Cook since 2015")
            + f"<w:moveTo>{line.format('Ran the kitchen')}</w:moveTo>")
    file = tmp_path / "strict.docx"
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr("word/document.xml", f"<w:document {w}><w:body>{body}</w:body></w:document>")
        for number in (1, 2):
            archive.writestr(f"word/header{number}.xml", f"<w:hdr {w}>{line.format('Sam Example')}</w:hdr>")
    assert documents.read_text(file) == "Sam Example\n\nCook since 2015\nRan the kitchen"


def test_stop_is_not_blamed_on_the_file(tmp_path, monkeypatch):
    def stopped(_path, _progress):
        raise documents.Stopped

    monkeypatch.setattr(documents, "_read_pdf", stopped)
    file = tmp_path / "long.pdf"
    file.write_bytes(b"%PDF")
    with pytest.raises(documents.Stopped):
        documents.read_text(file)


def test_word_tabs_breaks_and_text_boxes(tmp_path):
    w = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    mc = 'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    box = "<w:txbxContent><w:p><w:r><w:t>Languages: English</w:t></w:r></w:p></w:txbxContent>"
    body = ("<w:p><w:pPr><w:tabs><w:tab/></w:tabs></w:pPr><w:r><w:t>Shop Manager</w:t><w:tab/>"
            "<w:t>2019 to 2023</w:t><w:br/><w:t>Led a team</w:t></w:r></w:p>"
            f"<w:p><w:r><mc:AlternateContent><mc:Choice>{box}</mc:Choice><mc:Fallback>{box}"
            "</mc:Fallback></mc:AlternateContent></w:r></w:p>")
    file = tmp_path / "cv.docx"
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr("word/document.xml", f"<w:document {w} {mc}><w:body>{body}</w:body></w:document>")
    text = documents.read_text(file)
    assert "Shop Manager 2019 to 2023\nLed a team" in text and text.count("Languages") == 1


def test_a_file_without_readable_text_is_refused(tmp_path):
    noise = tmp_path / "noise.txt"
    noise.write_bytes(bytes(np.random.default_rng(1).integers(0, 256, 5000, np.uint8)))
    with pytest.raises(documents.DocumentError):
        documents.read_text(noise)
    wide = tmp_path / "notepad.txt"
    wide.write_text("A café that opened in spring, and its résumé.", encoding="utf-16")
    assert "café" in documents.read_text(wide)
    joined = "می\u200cخواهم نامه\u200cای بنویسم و می\u200cروم"  # invisible letters that Persian needs
    wide.write_text(joined, encoding="utf-8")
    assert documents.read_text(wide) == joined


# -- sound ------------------------------------------------------------------------------


class Deaf:
    def probability(self, _block):
        return 0.0


class Pulled(sources.Source):
    """A microphone that is pulled out after a moment, and perhaps comes back."""

    label, steady = "Desk microphone", True

    def __init__(self, returns):
        self.starts, self.returns, self.on = 0, returns, threading.Event()

    def start(self, on_block):
        self.starts += 1
        self.on = on = threading.Event()
        if self.starts == 1 or self.returns:
            def talk():
                for _ in range(10 if self.starts == 1 else 10_000):
                    if on.wait(0.01):
                        return
                    on_block(np.zeros(session_module.BLOCK, np.float32))
            threading.Thread(target=talk, daemon=True).start()

    def stop(self):
        self.on.set()


@pytest.mark.parametrize("returns", [True, False])
def test_a_lost_microphone_is_opened_again_or_explained(settings, monkeypatch, returns):
    monkeypatch.setattr(session_module, "_GONE", 0.4)
    monkeypatch.setattr(session_module, "_CHECK", 0.1)
    monkeypatch.setattr(session_module, "Detector", lambda: Deaf())
    events = []
    session = Session(settings, Library(None), History(), None, lambda *event: events.append(event))
    source = Pulled(returns)
    session.make_source, session.warm_up = lambda *_: source, lambda: None
    session.start()
    end = time.monotonic() + 5
    while time.monotonic() < end and source.starts < 2:
        time.sleep(0.02)
    time.sleep(0.9)
    problems = [value for name, value in events if name == "problem"]
    assert source.starts >= 2 and session.state == ("listening" if returns else "off")
    assert bool(problems) is not returns
    if problems:
        assert "Desk microphone" in problems[0].message and problems[0].fix
    session.stop()


def test_the_sound_check_notices_a_lost_microphone(settings, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from dash_app.engine import recorder
    from dash_app.ui.bridge.coach import SoundCheck

    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(sources, "create", lambda *_: Pulled(False))
    clock = [0.0]
    monkeypatch.setattr(recorder.time, "monotonic", lambda: clock[0])
    check = SoundCheck(settings)
    check.start()
    for _ in range(200):
        app.processEvents()
        threading.Event().wait(0.01)
        if check.label:
            break
    clock[0] = 10.0
    check._still_there()
    assert not check.on and "Desk microphone" in check.problem["title"]
    check.close()


def test_the_sound_check_says_when_it_hears_nothing(settings, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from dash_app.ui.bridge import coach

    QApplication.instance() or QApplication([])
    monkeypatch.setattr(sources, "create", lambda *_: Pulled(False))
    check = coach.SoundCheck(settings)
    check.start()
    for _ in range(coach.SILENT_FOR):
        assert not check.quiet
        check._still_there()
    assert check.quiet
    check._moved(0.9)
    assert check.heard and not check.quiet
    check.close()


def test_mac_capture_tries_again_and_leaves_nothing_running(monkeypatch):
    from dash_app.system import mac_sound

    monkeypatch.setattr(mac_sound, "capture_available", lambda: True)
    monkeypatch.setattr(mac_sound.time, "sleep", lambda _s: None)
    monkeypatch.setattr(mac_sound, "_ATTEMPTS", 3)
    capture, stop, builds = mac_sound.SystemAudioCapture(), threading.Event(), []
    stop.wait = lambda _seconds=None: stop.is_set()

    def build():
        builds.append(1)
        capture._started = len(builds) == 1
        capture._last_block_ts = -100.0  # nothing has arrived for a long time
        return capture._started

    capture._build_and_start = build
    capture._stop_event = stop
    build()
    capture._watchdog_loop()
    assert capture.lost and len(builds) == 4  # the first start and three more attempts
    capture._stream, capture._started = "stream", True
    capture._ended("an older stream", mac_sound._STOPPED_BY_PERSON)
    assert not capture.stopped_by_person
    capture._ended("stream", mac_sound._STOPPED_BY_PERSON)
    capture._watchdog_loop()
    assert capture.stopped_by_person and len(builds) == 4


def test_mac_shortcuts_leave_the_common_ones_alone():
    taken = {"Cmd+Shift+G", "Cmd+Shift+H", "Cmd+Shift+/", "Ctrl+Cmd+F", "Ctrl+Cmd+Q", "Ctrl+Cmd+Space"}
    assert not taken & {chord.replace(spec._MOD, "Ctrl+Cmd") for chord, _env in spec.HOTKEYS.values()}


def test_linux_shortcuts_leave_the_common_ones_alone():
    taken = {"Ctrl+Alt+L", "Ctrl+Alt+T", "Ctrl+Alt+Left", "Ctrl+Alt+Right", "Alt+Cmd+Left", "Alt+Cmd+Right"}
    linux_chords = {
        "Alt+Cmd+[" if name == "back" else "Alt+Cmd+]" if name == "forward"
        else chord.replace(spec._MOD, "Alt+Cmd")
        for name, (chord, _env) in spec.HOTKEYS.items()
    }
    assert not taken & linux_chords
