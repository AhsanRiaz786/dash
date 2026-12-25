import json

import pytest

from dash_app.core import envimport, keys, log, paths, spec, store
from dash_app.core.settings import Settings
from dash_app.engine.history import History
from dash_app.engine.practice import OWN, Deck, Own, read_questions


def test_defaults_then_saved_values_survive_a_restart():
    settings = Settings()
    assert settings.get("overlay.width") == 460
    settings.set("overlay.width", 520)
    assert Settings().get("overlay.width") == 520


def test_values_are_limited_and_checked():
    settings = Settings()
    assert settings.set("overlay.opacity", 5) == 40
    assert settings.set("question.confidence", "70") == 70
    with pytest.raises(ValueError):
        settings.set("provider", "somewhere-else")


def test_a_damaged_file_is_set_aside_and_defaults_are_used():
    paths.settings_file().write_text("{not json", encoding="utf-8")
    settings = Settings()
    assert settings.recovered and settings.get("provider") == "groq"
    assert len(list(paths.data_dir().glob("settings-damaged-*.json"))) == 1
    assert store.damaged[-1] == "settings"


def test_a_damaged_database_is_set_aside_and_a_new_one_works():
    paths.database_file().write_bytes(b"not a database at all" * 200)
    history = History()
    history.add("typed", "Does it open?", "Yes.", "groq", 0.1)
    assert len(history.find("open")) == 1
    assert len(list(paths.data_dir().glob("dash-damaged-*.db"))) == 1


def test_damaged_own_questions_are_kept_aside():
    paths.own_questions_file().write_text("[{broken", encoding="utf-8")
    own = Own()
    assert own.questions == [] and own.add(read_questions("Why this company?")) == 1
    assert "[{broken" in next(paths.data_dir().glob("my-questions-damaged-*.json")).read_text()


def test_no_more_questions_are_counted_than_kept():
    own = Own()
    assert own.add(read_questions("\n".join(f"Question number {n}?" for n in range(250)))) == 200


def test_an_interview_never_repeats_a_question():
    own = Own()
    own.add(read_questions("Why do you want this job?"))
    dealt = Deck(own).deal(OWN, 5)
    assert dealt[0].topic == OWN and len({q.text for q in dealt}) == 5


def test_reset_keeps_what_describes_the_person():
    settings = Settings()
    settings.update({"profile.about": "I build things.", "overlay.width": 600,
                     "app.welcomed": True})
    settings.reset()
    assert settings.get("overlay.width") == 460
    assert settings.get("profile.about") == "I build things."
    assert settings.get("app.welcomed") is True


def test_listeners_hear_real_changes_only():
    settings, heard = Settings(), []
    settings.on_change(lambda key, value: heard.append((key, value)))
    settings.set("overlay.width", 460)
    settings.set("overlay.width", 500)
    assert heard == [("overlay.width", 500)]


def test_keys_stay_out_of_every_file():
    keys.put("groq", "gsk_abcdef1234567890")
    Settings().set("overlay.width", 500)
    log.setup().warning("sent gsk_abcdef1234567890 and ?key=AIzaSyA1234567")
    for handler in log.setup().handlers:
        handler.flush()
    written = "".join(file.read_text(encoding="utf-8", errors="ignore")
                      for file in paths.data_dir().rglob("*") if file.is_file())
    assert "1234567890" not in written and "SyA1234567" not in written
    assert keys.hint("groq") == "•••• 7890"
    keys.put("groq", "")
    assert keys.get("groq") == ""


def test_shortcut_defaults_are_unique():
    chords = [chord for chord, _ in spec.HOTKEYS.values()]
    assert len(chords) == len(set(chords))


ENV = """
# comment
GROQ_API_KEY=gsk_real_key_123
GROQ_API_KEY_FALLBACK=
GEMINI_API_KEY=your_gemini_api_key_here
LLM_MODEL=llama-3.3-70b-versatile
OVERLAY_DEMO_MODE=0   # hidden
HINT_DISPLAY_SECONDS="20"
HOTKEY_TEXT=<ctrl>+<alt>+t
HOTKEY_PIN=<cmd>+'
CLUTCH_INPUT_DEVICE=blackhole
MIN_CLASSIFIER_CONFIDENCE=lots
"""


def test_env_file_is_previewed_then_applied(tmp_path):
    file = tmp_path / "old.env"
    file.write_text(ENV, encoding="utf-8")
    preview = envimport.read(file, windows=True)
    assert preview.keys == {"groq": "gsk_real_key_123"}
    assert preview.settings == {
        "overlay.in_capture": False, "overlay.seconds": 20, "hotkey.text": "Ctrl+Alt+T",
        "audio.source": "device", "audio.device": "blackhole"}
    assert len(preview.notes) == 2  # a retired model and a bad number
    assert keys.get("groq") == "" and file.read_text(encoding="utf-8") == ENV

    settings = Settings()
    envimport.apply(preview, settings)
    assert keys.get("groq") == "gsk_real_key_123"
    assert settings.get("overlay.seconds") == 20
    assert "gsk_real_key_123" not in json.dumps(paths.settings_file().read_text())


# Every name the settings file of the first version could hold.
OLD_NAMES = """
GROQ_API_KEY GROQ_API_KEY_FALLBACK GEMINI_API_KEY GEMINI_MODEL GEMINI_AUDIO_MODEL HOTKEY_PROVIDER
GROQ_VISION_MODEL HOTKEY_MAX_TOKENS HOTKEY_TEXT HOTKEY_IMAGE HOTKEY_CLEAR DOUBLE_CMD_RECALL
DOUBLE_CMD_WINDOW_S HOTKEY_BACK HOTKEY_FORWARD HOTKEY_PIN HOTKEY_SCREENSHOT IMAGE_CONTEXT_MAX
HOTKEY_PROVIDER_GROQ HOTKEY_PROVIDER_GEMINI HOTKEY_HIDE HOTKEY_HELP MEMORY_MAX_TURNS MEMORY_PERSIST
MEMORY_FILE MEMORY_SESSION_TTL_MINUTES ANONYMIZED_TELEMETRY CHROMA_PATH DATA_PATH MODELS_PATH
WHISPER_MODEL EMBEDDER_MODEL LLM_MODEL OLLAMA_MODEL OLLAMA_URL AUDIO_CHUNK_SECONDS
HINT_DISPLAY_SECONDS TOP_K_CHUNKS OVERLAY_SCREEN OVERLAY_DEMO_MODE MIN_CLASSIFIER_CONFIDENCE
CLUTCH_INPUT_DEVICE MERGE_WINDOW_SECONDS QUESTION_LOG QUESTION_LOG_FILE
"""


def test_every_old_env_name_has_a_home():
    known = set(spec.BY_ENV) | set(envimport._KEYS) | {"CLUTCH_INPUT_DEVICE"}
    # Folders are fixed in the app; the last three never had an effect.
    gone = {"MEMORY_FILE", "QUESTION_LOG_FILE", "CHROMA_PATH", "DATA_PATH", "MODELS_PATH",
            "EMBEDDER_MODEL", "ANONYMIZED_TELEMETRY", "AUDIO_CHUNK_SECONDS"}
    names = set(OLD_NAMES.split())
    assert names <= known | gone, names - known - gone


def test_impossible_numbers_and_empty_addresses_fall_back(tmp_path):
    file = tmp_path / "settings.json"
    file.write_text('{"overlay.width": 1e999, "audio.sensitivity": NaN, "answer.style": "points"}')
    settings = Settings(file)
    assert settings.get("overlay.width") == spec.BY_KEY["overlay.width"].default
    assert settings.get("audio.sensitivity") == spec.BY_KEY["audio.sensitivity"].default
    assert settings.get("answer.style") == "points"
    settings.set("ollama.url", "http://localhost:1")
    assert settings.set("ollama.url", "  ") == spec.BY_KEY["ollama.url"].default
