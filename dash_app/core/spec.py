"""The one list of every setting Dash has.

Each entry carries its default, its limits and the old `.env` name it came
from, so validation, reset and import all read the same table.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any, Optional, Tuple

from dash_app.core import address
from dash_app.core.companies import ADDED, COMPANIES

_MAC = sys.platform == "darwin"
_LINUX = sys.platform.startswith("linux")
# Ctrl+Alt is free in most Windows apps; on Linux Ctrl+Alt+L locks the screen, so use Alt+Super (Alt+Cmd).
_MOD = "Ctrl+Cmd" if _MAC else "Alt+Cmd" if _LINUX else "Ctrl+Alt"  # the Mac already uses Shift and Command with most letters


@dataclass(frozen=True)
class Setting:
    key: str
    default: Any
    env: str = ""
    choices: Tuple[Any, ...] = ()
    low: Optional[float] = None
    high: Optional[float] = None

    def clean(self, value: Any) -> Any:
        """Return a valid value of the right type, or raise ValueError."""
        kind = type(self.default)
        if kind in (int, float) and not -1e12 < float(value) < 1e12:  # also refuses NaN
            raise ValueError(f"{self.key}: {value!r} is out of range")
        if self.key.endswith(".url") and not str(value).strip():
            return self.default  # an emptied address means the usual one
        if kind is bool:
            if isinstance(value, str):
                return value.strip().lower() in ("1", "true", "yes", "on")
            return bool(value)
        if kind is int:
            value = int(float(value))
        elif kind is float:
            value = float(value)
        else:
            value = str(value).strip()
            if self.key.endswith(".url"):
                value = address.complete(value)
                if not address.sound(value):
                    raise ValueError(f"{self.key} is not the address of one server")
        if self.choices and value not in self.choices:
            raise ValueError(f"{self.key}: {value!r} is not one of {self.choices}")
        if self.low is not None:
            value = max(kind(self.low), value)
        if self.high is not None:
            value = min(kind(self.high), value)
        return value


PROVIDERS = (*COMPANIES, "ollama", "other")

_ANSWERS = [
    Setting("provider", "groq", "HOTKEY_PROVIDER", PROVIDERS),
    Setting("provider.fallback", True),
    Setting("groq.model", "openai/gpt-oss-120b", "LLM_MODEL"),
    Setting("groq.vision_model", "qwen/qwen3.8-27b", "GROQ_VISION_MODEL"),
    Setting("groq.url", "https://api.groq.com/openai/v1"),
    Setting("gemini.model", "gemini-3.8-flash", "GEMINI_MODEL"),
    Setting("gemini.fast_model", "gemini-3.5-flash-lite", "GEMINI_AUDIO_MODEL"),
    Setting("gemini.url", "https://generativelanguage.googleapis.com/v1beta"),
    Setting("ollama.model", "llama3.2:3b", "OLLAMA_MODEL"),
    Setting("ollama.url", "http://localhost:11434", "OLLAMA_URL"),
    Setting("ollama.works", False),  # it answered when Dash last checked
    # Empty until the person sets one up. OpenAI shares its address with speech, further down.
    *(Setting(f"{name}.model", "") for name in ADDED),
    *(Setting(f"{name}.url", COMPANIES[name].url) for name in ADDED if name != "openai"),
    # Anything else that speaks the OpenAI chat format: LM Studio, a server at work and so on.
    Setting("other.model", ""),
    Setting("other.url", "https://api.openai.com/v1"),
    Setting("answer.style", "spoken", choices=("spoken", "points", "detailed")),
    Setting("answer.length", "medium", choices=("short", "medium", "long")),
    Setting("answer.max_tokens", 1024, "HOTKEY_MAX_TOKENS", low=128, high=8192),
    Setting("answer.creativity", 0.2, "GEMINI_TEMPERATURE", low=0.0, high=1.0),
    Setting("answer.timeout", 45, "GEMINI_TIMEOUT", low=5, high=180),
    Setting("answer.auto", True),
    Setting("question.confidence", 65, "MIN_CLASSIFIER_CONFIDENCE", low=0, high=100),
    Setting("question.meetings", True),  # ordinary questions too, not only those of an interview
    Setting("question.pause", 1.5, "MERGE_WINDOW_SECONDS", low=0.3, high=6.0),
]

STT_PROVIDERS = ("local", "groq", "gemini", "elevenlabs", "deepgram", "assemblyai", "openai", "mistral", "other")

_AUDIO = [
    Setting("audio.source", "system", choices=("system", "mic", "device")),
    Setting("audio.device", ""),
    Setting("audio.model", "base.en", "WHISPER_MODEL", ("tiny.en", "base.en", "small.en")),
    Setting("audio.download", ""),       # the speech files the person asked for, until all of them are here
    Setting("audio.download_paused", False),
    Setting("audio.sensitivity", 50, low=0, high=100),
    Setting("audio.filter", 50, low=0, high=100),
    Setting("audio.words", ""),     # names and words the person expects to hear
    Setting("audio.learn", True),   # find more of them in the documents and in About you
    Setting("audio.context", False),   # and on the screen, which sends a picture to the model that answers
    Setting("calls.notice", True),  # see which app uses the microphone, and offer to listen when a call begins
    Setting("stt.provider", "local", choices=STT_PROVIDERS),
    Setting("stt.language", "en"),
    Setting("stt.fast_end", True),
    Setting("stt.groq.model", "whisper-large-v3-turbo"),
    Setting("stt.gemini.model", "gemini-transcribe-live-1"),
    Setting("stt.elevenlabs.model", "scribe_v3_live"),
    Setting("stt.deepgram.model", "flux-general-en"),
    Setting("stt.assemblyai.model", "assemblyai-stt-3-7-realtime-agent"),
    Setting("stt.openai.model", "gpt-live-transcribe"),
    Setting("stt.mistral.model", "voxtral-mini-transcribe-realtime-3"),
    Setting("stt.other.model", "whisper-1"),
    Setting("elevenlabs.url", "https://api.elevenlabs.io"),
    Setting("deepgram.url", "https://api.deepgram.com"),
    Setting("assemblyai.url", "https://streaming.assemblyai.com"),
    Setting("openai.url", "https://api.openai.com/v1"),
    Setting("mistral.url", "https://api.mistral.ai/v1"),
]

_OVERLAY = [
    Setting("overlay.width", 460, low=340, high=760),
    Setting("overlay.max_height", 70, low=30, high=95),
    Setting("overlay.opacity", 96, low=60, high=100),
    Setting("overlay.text_size", 14, low=11, high=22),
    # "auto" is the dark side of the theme of Dash. The soft theme has none, so there it is light.
    Setting("overlay.theme", "auto", choices=("auto", "dark", "light", "system")),
    Setting("overlay.corner", "top-right",
            choices=("top-left", "top-right", "bottom-left", "bottom-right", "custom")),
    Setting("overlay.x", 0),
    Setting("overlay.y", 0),
    Setting("overlay.screen", "auto", "OVERLAY_SCREEN"),
    Setting("overlay.seconds", 12, "HINT_DISPLAY_SECONDS", low=4, high=120),
    Setting("overlay.cards", 12, "OVERLAY_MAX_CARDS", low=1, high=40),
    Setting("overlay.pinned", False),
    Setting("overlay.told", False),  # how to bring a closed answer back was shown
    Setting("overlay.in_capture", True, "OVERLAY_DEMO_MODE"),
    # The small tag at the edge of the screen. `at` is how far along that edge it sits.
    Setting("tag.on", True),
    Setting("tag.shape", "round", choices=("round", "bar")),
    Setting("tag.screen", "auto"),
    Setting("tag.side", "bottom", choices=("left", "right", "top", "bottom")),
    Setting("tag.at", 0.5, low=0.0, high=1.0),
    # The bar in front of other apps: how far along and down its screen.
    Setting("bar.screen", "auto"),
    Setting("bar.x", 0.5, low=0.0, high=1.0),
    Setting("bar.y", 0.88, low=0.0, high=1.0),
    Setting("bar.told", False),      # how to bring it back was shown
    Setting("frame.on", True),       # colour around the screen while Dash listens
]

_DOCUMENTS = [
    Setting("documents.use", True),
    Setting("documents.passages", 3, "TOP_K_CHUNKS", low=1, high=10),
    Setting("profile.about", ""),
    Setting("profile.uses", ""),     # what they want help with, for the start page only
    Setting("profile.goal", ""),     # the role or the meeting they are preparing for
]

_PRIVACY = [
    Setting("memory.turns", 5, "MEMORY_MAX_TURNS", low=0, high=20),
    Setting("memory.images", 3, "IMAGE_CONTEXT_MAX", low=0, high=6),
    Setting("memory.resume", True, "MEMORY_PERSIST"),
    Setting("memory.resume_minutes", 120, "MEMORY_SESSION_TTL_MINUTES", low=5, high=1440),
    Setting("memory.since", 0.0),    # nothing before this moment is picked up again
    Setting("history.save", True, "QUESTION_LOG"),
    Setting("screen.look", False),   # a picture goes with a question that points at the screen
    Setting("notes.on", False),      # write down what is said while Dash listens, and make notes of it
    Setting("notes.voice", True),    # hear the person's own microphone next to the call
    Setting("notes.text", False),    # keep everything that was said, not only what the notes rest on
    Setting("notes.name", ""),       # what the others call the person, to know which tasks are theirs
    Setting("notes.told", False),    # the person was told to ask the others first
    Setting("practice.topic", "About you"),
]

HOTKEYS = {
    "listen": (f"{_MOD}+L", ""),
    "dictate": (f"{_MOD}+W", ""),
    "bar": (f"{_MOD}+J", ""),
    "text": (f"{_MOD}+G", "HOTKEY_TEXT"),
    "region": (f"{_MOD}+I", "HOTKEY_IMAGE"),
    "screen": (f"{_MOD}+9", "HOTKEY_SCREENSHOT"),
    "back": (f"{_MOD}+[" if _LINUX else f"{_MOD}+Left", "HOTKEY_BACK"),
    "forward": (f"{_MOD}+]" if _LINUX else f"{_MOD}+Right", "HOTKEY_FORWARD"),
    "pin": (f"{_MOD}+P", "HOTKEY_PIN"),
    "hide": (f"{_MOD}+H", "HOTKEY_HIDE"),
    "help": (f"{_MOD}+/", "HOTKEY_HELP"),
    "clear": (f"{_MOD}+X", "HOTKEY_CLEAR"),
    "groq": (f"{_MOD}+1", "HOTKEY_PROVIDER_GROQ"),
    "gemini": (f"{_MOD}+2", "HOTKEY_PROVIDER_GEMINI"),
}

_KEYS = [Setting(f"hotkey.{name}", chord, env) for name, (chord, env) in HOTKEYS.items()] + [
    Setting("hotkey.double_tap", True, "DOUBLE_CMD_RECALL"),
    Setting("hotkey.double_tap_seconds", 0.45, "DOUBLE_CMD_WINDOW_S", low=0.2, high=1.0),
]

_APP = [
    Setting("app.theme", "glass", choices=("system", "light", "dark", "signature", "cute", "festive", "glass")),
    Setting("app.reduce_motion", False),
    Setting("app.sounds", True),     # a few soft ones, never during a call
    Setting("app.keep_running", True),
    Setting("app.welcomed", False),
    Setting("app.welcome_step", 0, low=0, high=20),
    Setting("app.seen_edition", ""),
    Setting("app.guided", False),
    Setting("app.slim", False),      # the menu is folded to its icons
    Setting("app.suggest", True),    # learn from this computer what the person usually does at which hour
    Setting("app.habits", ""),       # the kinds and times of what they did, nothing else
    Setting("app.sent_away", ""),    # suggestions they did not want, and until when
    Setting("app.updates", True),   # new versions go in by themselves when Dash closes
    Setting("help.reports", False),  # send a report when something breaks; only ever on after a yes
    Setting("help.asked", False),    # the person answered, so Dash never asks again
]

ALL = _ANSWERS + _AUDIO + _OVERLAY + _DOCUMENTS + _PRIVACY + _KEYS + _APP
BY_KEY = {setting.key: setting for setting in ALL}
BY_ENV = {setting.env: setting for setting in ALL if setting.env}

# "Reset settings" leaves these alone: they describe the person, not a preference.
# Who gets the questions stays as well, so that nobody else ever sees them by surprise.
KEEP_ON_RESET = ("app.welcomed", "app.seen_edition", "app.suggest", "app.habits", "profile.about", "profile.goal", "profile.uses", "notes.name", "memory.since", "audio.words",
                 "provider", "provider.fallback", "groq.url", "gemini.url", "ollama.url", "ollama.model",
                 "audio.download", "audio.download_paused", "ollama.works", "other.url", "other.model",
                 "stt.provider", "stt.other.model", "elevenlabs.url", "deepgram.url", "assemblyai.url", "openai.url",
                 "mistral.url",
                 # Nor does Dash keep or send more than it was allowed to.
                 *(f"{name}.model" for name in ADDED), *(f"{name}.url" for name in ADDED),
                 "documents.use", "history.save", "audio.context", "app.updates", "help.reports", "help.asked", *(one.key for one in _PRIVACY if one.key.startswith("memory.")))
