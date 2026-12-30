"""Provider registry and factory for local, REST, and streaming speech-to-text."""

from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from dash_app.core import keys, spec
from dash_app.core.address import at_home, here
from dash_app.core.settings import Settings
from dash_app.engine.answers import saved_key
from dash_app.engine.catalog import needed
from dash_app.engine import errors
from dash_app.engine.errors import AnswerError
from dash_app.engine.stt import (assemblyai, base, clips, deepgram, elevenlabs, gemini, lasting,
                                 mistral, openai_stt)
from dash_app.engine.stt.base import LiveSTT, TranscriptEvent

__all__ = [
    "NAMES",
    "SHORT_NAMES",
    "CURATED_MODELS",
    "DEFAULT_MODEL",
    "SHARED_KEY_PROVIDERS",
    "DEDICATED_KEY_PROVIDERS",
    "STREAMING_PROVIDERS",
    "LiveSTT",
    "TranscriptEvent",
    "provider_key",
    "provider_url",
    "stt_ready",
    "stt_needs_local_models",
    "stt_private",
    "create_stream",
    "transcribe_clip",
    "test_key",
]

NAMES: Dict[str, str] = {
    "local": "On this computer",
    "groq": "Groq",
    "gemini": "Gemini",
    "elevenlabs": "ElevenLabs",
    "deepgram": "Deepgram",
    "assemblyai": "AssemblyAI",
    "openai": "OpenAI",
    "mistral": "Mistral",
    "other": "Custom server",
}

SHORT_NAMES: Dict[str, str] = {
    "local": "This computer",
    "groq": "Groq",
    "gemini": "Gemini",
    "elevenlabs": "ElevenLabs",
    "deepgram": "Deepgram",
    "assemblyai": "AssemblyAI",
    "openai": "OpenAI",
    "mistral": "Mistral",
    "other": "Your server",
}

SHARED_KEY_PROVIDERS: Tuple[str, ...] = ("groq", "gemini", "other")
DEDICATED_KEY_PROVIDERS: Tuple[str, ...] = ("elevenlabs", "deepgram", "assemblyai", "openai", "mistral")
STREAMING_PROVIDERS: Tuple[str, ...] = ("gemini", "elevenlabs", "deepgram", "assemblyai", "openai", "mistral")

DEFAULT_MODEL: Dict[str, str] = {
    "groq": "whisper-large-v3-turbo",
    "gemini": "gemini-transcribe-live-1",
    "elevenlabs": "scribe_v3_live",
    "deepgram": "flux-general-en",
    "assemblyai": "assemblyai-stt-3-7-realtime-agent",
    "openai": "gpt-live-transcribe",
    "mistral": "voxtral-mini-transcribe-realtime-3",
    "other": "whisper-1",
}

CURATED_MODELS: Dict[str, List[Dict[str, str]]] = {
    "groq": [{"id": "whisper-large-v3-turbo", "label": "Whisper Turbo", "note": "Quickest"},
             {"id": "whisper-large-v3", "label": "Whisper Large", "note": "Hears more exactly"}],
    "gemini": [{"id": "gemini-transcribe-live-1", "label": "Gemini Transcribe Live", "note": ""}],
    "elevenlabs": [{"id": "scribe_v3_live", "label": "Scribe v3 Live", "note": "Notices when a question ends"},
                   {"id": "scribe_v2_realtime", "label": "Scribe v2", "note": "The one before"}],
    "deepgram": [{"id": "flux-general-en", "label": "Flux", "note": "Notices when a question ends"},
                 {"id": "nova-3", "label": "Nova-3", "note": "For difficult sound"}],
    "assemblyai": [{"id": "assemblyai-stt-3-7-realtime-agent", "label": "Realtime Agent", "note": "Quickest"},
                   {"id": "assemblyai-stt-3-7-realtime", "label": "Realtime", "note": "More even"},
                   {"id": "universal-3-6-pro", "label": "Universal Pro", "note": "Hears most exactly"}],
    "openai": [{"id": "gpt-live-transcribe", "label": "GPT Live Transcribe", "note": "Quickest"},
               {"id": "gpt-transcribe", "label": "GPT Transcribe", "note": "Hears more exactly"}],
    "mistral": [{"id": "voxtral-mini-transcribe-realtime-3", "label": "Voxtral Realtime", "note": ""}],
}
_LIVE: Dict[str, Any] = {
    "elevenlabs": elevenlabs.ElevenLabsSTT, "gemini": gemini.GeminiSTT, "deepgram": deepgram.DeepgramSTT,
    "assemblyai": assemblyai.AssemblyAISTT, "openai": openai_stt.OpenAISTT, "mistral": mistral.MistralSTT}


def provider_url(settings: Settings, provider: str = "") -> str:
    who = provider or settings.get("stt.provider")
    key = f"{who}.url"
    if key in spec.BY_KEY:
        return settings.get(key)
    return ""


def provider_key(settings: Settings, provider: str = "") -> str:
    """Return the site-bound key for `provider`, or empty when missing or unreadable."""
    who = provider or settings.get("stt.provider")
    if who == "local" or who not in keys.NAMES:
        return ""
    try:
        return saved_key(settings, who)
    except keys.KeyStoreError:
        return ""


def stt_model(settings: Settings, provider: str = "") -> str:
    who = provider or settings.get("stt.provider")
    if who == "local":
        return settings.get("audio.model")
    setting_key = f"stt.{who}.model"
    if setting_key in spec.BY_KEY:
        return settings.get(setting_key) or DEFAULT_MODEL.get(who, "")
    return DEFAULT_MODEL.get(who, "")


def stt_needs_local_models(settings: Settings) -> bool:
    return settings.get("stt.provider") == "local"


def stt_ready(settings: Settings) -> bool:
    """True when the chosen speech engine can start listening right now."""
    who = settings.get("stt.provider")
    if who == "local":
        return all(item.ready for item in needed(settings.get("audio.model")))
    if who == "other":
        url = provider_url(settings, "other")
        return bool(url and stt_model(settings, "other"))
    if who == "groq":
        return bool(provider_key(settings, "groq") or provider_key(settings, "groq_backup"))
    return bool(provider_key(settings, who))


def stt_private(settings: Settings) -> bool:
    """True only when audio stays on this computer or the user's own home network."""
    who = settings.get("stt.provider")
    if who == "local":
        return True
    url = provider_url(settings, who)
    return bool(url) and (here(url) or at_home(url))


def knows_turns(settings: Settings) -> bool:
    who = settings.get("stt.provider")
    return who in STREAMING_PROVIDERS and _LIVE[who]("", stt_model(settings, who), "", language=settings.get("stt.language")).turns


def _engine(settings: Settings, terms: Sequence[str], patience: float) -> LiveSTT:
    who = settings.get("stt.provider")
    url, model, language = provider_url(settings, who), stt_model(settings, who), settings.get("stt.language")
    key = provider_key(settings, who)
    if who in ("groq", "other"):
        backup = provider_key(settings, "groq_backup") if who == "groq" else ""
        if who == "groq" and not (key or backup):
            raise errors.no_key("Groq")
        return clips.ClipSTT(who, url, model, key or backup, backup_key=backup if key else "", language=language,
                             terms=terms, patience=patience)
    return _LIVE[who](url, model, key, language=language, terms=terms)


def create_stream(settings: Settings, terms: Sequence[str] = (), patience: float = 6.0) -> LiveSTT:
    """The chosen service. For `patience` seconds it is tried again before it counts as lost."""
    if settings.get("stt.provider") in STREAMING_PROVIDERS:
        return lasting.Lasting(lambda known: _engine(settings, known, patience), terms, patience)
    return _engine(settings, terms, patience)


def transcribe_clip(settings: Settings, audio: np.ndarray, strictness: int = 50, terms: Sequence[str] = ()) -> str:
    """Write down one finished recording with the chosen service."""
    who = settings.get("stt.provider")
    if who in STREAMING_PROVIDERS:
        return base.write_clip(_engine(settings, terms, 0), audio)
    key, backup = provider_key(settings, who), provider_key(settings, "groq_backup") if who == "groq" else ""
    return clips.transcribe_rest(who, provider_url(settings, who), stt_model(settings, who), key or backup, audio,
                                 backup_key=backup if key else "", language=settings.get("stt.language"),
                                 terms=terms, strictness=strictness)


def test_key(provider: str, url: str, key: str, timeout: int = 12) -> List[str]:
    """Verify a dedicated STT provider's API key and return its curated models."""
    checks = {
        "elevenlabs": elevenlabs.test_key,
        "deepgram": deepgram.test_key,
        "assemblyai": assemblyai.test_key,
        "openai": openai_stt.test_key,
        "mistral": mistral.test_key,
        "gemini": gemini.test_key,
    }
    fn = checks.get(provider)
    if fn is None:
        raise AnswerError("no_model", f"Unknown speech provider: {provider}",
                          "Choose one in Settings, Listening.")
    return fn(url, key, timeout=timeout)
