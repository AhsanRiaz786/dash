"""Provider registry and factory for local, REST, and streaming speech-to-text."""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from dash_app.core import keys, spec
from dash_app.core.address import at_home, here
from dash_app.core.settings import Settings
from dash_app.engine.answers import saved_key
from dash_app.engine.catalog import needed
from dash_app.engine.errors import AnswerError
from dash_app.engine.stt import (assemblyai, deepgram, elevenlabs, gemini, groq_stt,
                                 mistral, openai_stt)
from dash_app.engine.stt.base import LiveSTT, TranscriptEvent
from dash_app.engine.stt.local import LocalSTT

__all__ = [
    "NAMES",
    "SHORT_NAMES",
    "CURATED_MODELS",
    "DEFAULT_MODEL",
    "SHARED_KEY_PROVIDERS",
    "DEDICATED_KEY_PROVIDERS",
    "STREAMING_PROVIDERS",
    "LiveSTT",
    "LocalSTT",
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
    "groq": [
        {"id": "whisper-large-v3-turbo", "label": "Whisper Large v3 Turbo", "note": "Fastest REST transcription (216x real-time)"},
        {"id": "whisper-large-v3", "label": "Whisper Large v3", "note": "Highest accuracy for tough accents"},
    ],
    "gemini": [
        {"id": "gemini-transcribe-live-1", "label": "Gemini Transcribe Live 1", "note": "Streaming over Gemini Live with smart punctuation"},
        {"id": "gemini-transcribe-1", "label": "Gemini Transcribe 1", "note": "Batch transcription for recordings"},
    ],
    "elevenlabs": [
        {"id": "scribe_v3_live", "label": "Scribe v3 Live", "note": "Lowest latency with turn prediction and resume"},
        {"id": "scribe_v2_realtime", "label": "Scribe v2 Realtime", "note": "Steady VAD streaming"},
    ],
    "deepgram": [
        {"id": "flux-general-en", "label": "Flux General (English)", "note": "Fast turn-aware streaming built for live speech"},
        {"id": "flux-general-multi", "label": "Flux General (Multilingual)", "note": "Turn-aware streaming across languages"},
        {"id": "nova-3", "label": "Nova-3", "note": "High-accuracy streaming and batch fallback"},
    ],
    "assemblyai": [
        {"id": "assemblyai-stt-3-7-realtime-agent", "label": "STT 3.7 Realtime Agent", "note": "Fastest turn detection for live questions"},
        {"id": "assemblyai-stt-3-7-realtime", "label": "STT 3.7 Realtime", "note": "Low-latency streaming with rich formatting"},
        {"id": "universal-3-6-pro", "label": "Universal 3.6 Pro", "note": "Maximum accuracy across accents"},
    ],
    "openai": [
        {"id": "gpt-live-transcribe", "label": "GPT Live Transcribe", "note": "GA realtime streaming at 24 kHz"},
        {"id": "gpt-transcribe", "label": "GPT Transcribe", "note": "High-accuracy batch model"},
        {"id": "gpt-realtime-whisper", "label": "GPT Realtime Whisper", "note": "Fast streaming Whisper variant"},
    ],
    "mistral": [
        {"id": "voxtral-mini-transcribe-realtime-3", "label": "Voxtral Mini Realtime 3", "note": "240 ms streaming delay with instant flush"},
    ],
}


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


def create_stream(settings: Settings) -> LiveSTT:
    """Build the configured cloud speech engine (streaming WS or fast REST worker)."""
    who = settings.get("stt.provider")
    url = provider_url(settings, who)
    model = stt_model(settings, who)
    language = settings.get("stt.language")
    eager = bool(settings.get("stt.eager"))
    key = provider_key(settings, who)

    if who == "groq":
        backup = ""
        try:
            backup = saved_key(settings, "groq_backup")
        except keys.KeyStoreError:
            backup = ""
        if not key and backup:
            key, backup = backup, ""
        if not key:
            raise AnswerError("no_key", "There is no Groq key yet.", "Add one in Settings, AI account.")
        return groq_stt.GroqLiveSTT("groq", url, model, key, backup_key=backup, language=language)
    if who == "other":
        return groq_stt.GroqLiveSTT("other", url, model, key, language=language)
    if who == "elevenlabs":
        return elevenlabs.ElevenLabsSTT(url, model, key, language=language, eager=eager)
    if who == "gemini":
        return gemini.GeminiSTT(url, model, key, language=language,
                                smart=bool(settings.get("stt.gemini.smart")))
    if who == "deepgram":
        return deepgram.DeepgramSTT(url, model, key, language=language, eager=eager)
    if who == "assemblyai":
        return assemblyai.AssemblyAISTT(url, model, key, language=language)
    if who == "openai":
        return openai_stt.OpenAISTT(url, model, key, language=language)
    if who == "mistral":
        return mistral.MistralSTT(url, model, key, language=language)
    raise AnswerError("no_model", f"Unknown speech provider: {who}", "Choose one in Settings, Listening.")


def transcribe_clip(settings: Settings, audio: np.ndarray, strictness: int = 50) -> str:
    """Transcribe one finished clip with the selected cloud speech provider."""
    who = settings.get("stt.provider")
    url = provider_url(settings, who)
    model = stt_model(settings, who)
    language = settings.get("stt.language")
    key = provider_key(settings, who)

    if who == "groq":
        backup = ""
        try:
            backup = saved_key(settings, "groq_backup")
        except keys.KeyStoreError:
            backup = ""
        if not key and backup:
            key, backup = backup, ""
        return groq_stt.transcribe_rest("groq", url, model, key, audio,
                                        backup_key=backup, language=language, strictness=strictness)
    if who == "other":
        return groq_stt.transcribe_rest("other", url, model, key, audio,
                                        language=language, strictness=strictness)
    if who == "elevenlabs":
        return elevenlabs.transcribe_batch(url, key, audio, model=model, language=language)
    if who == "gemini":
        return gemini.transcribe_batch(url, key, audio, model=model, language=language,
                                       smart=bool(settings.get("stt.gemini.smart")))
    if who == "deepgram":
        return deepgram.transcribe_batch(url, key, audio, model=model, language=language)
    if who == "assemblyai":
        return assemblyai.transcribe_batch(url, key, audio, model=model, language=language)
    if who == "openai":
        return openai_stt.transcribe_batch(url, key, audio, model=model,
                                           language=language, strictness=strictness)
    if who == "mistral":
        return mistral.transcribe_batch(url, key, audio, model=model,
                                        language=language, strictness=strictness)
    raise AnswerError("no_models", "The speech files are not on this computer yet.",
                      "Download them in Settings, Listening.")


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
