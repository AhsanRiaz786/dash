"""Where Dash listens: a microphone, or the sound the computer is playing."""

from __future__ import annotations

import sys
import threading
from typing import Callable, List, Optional

import numpy as np

from dash_app.core import log
from dash_app.engine.sound import Converter

_log = log.get("audio")
OnBlock = Callable[[np.ndarray], None]


class AudioError(RuntimeError):
    """`fix` says what the person can do about it."""

    def __init__(self, message: str, fix: str = "", kind: str = "audio") -> None:
        super().__init__(message)
        self.message, self.fix, self.kind = message, fix, kind


class Source:
    """Starts, pushes 16 kHz blocks from its own thread, and stops."""

    label = ""

    def start(self, on_block: OnBlock) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    def moved(self) -> bool:
        """True when the system switched to another device and we should follow."""
        return False


def microphones() -> List[str]:
    """Names of the inputs people would recognise, without duplicates."""
    import sounddevice

    try:
        hosts = sounddevice.query_hostapis()
        preferred = next((h for h in hosts if "WASAPI" in h["name"]), hosts[0]) if hosts else None
        devices = sounddevice.query_devices()
    except Exception as error:
        _log.warning("Could not list microphones: %s", type(error).__name__)
        return []
    names = [devices[i]["name"] for i in (preferred["devices"] if preferred else [])
             if devices[i]["max_input_channels"] > 0]
    return list(dict.fromkeys(names))


class Microphone(Source):
    def __init__(self, name: str = "") -> None:
        self._name = name
        self._stream = None
        self.label = name or "Default microphone"

    def _device(self) -> Optional[int]:
        import sounddevice

        if not self._name:
            return None
        wanted = self._name.lower()
        for index, device in enumerate(sounddevice.query_devices()):
            if device["max_input_channels"] > 0 and wanted in device["name"].lower():
                return index
        raise AudioError(f"“{self._name}” is not connected.",
                         "Plug it in, or choose another microphone in Settings, Listening.")

    def start(self, on_block: OnBlock) -> None:
        import sounddevice

        try:
            device = self._device()
            info = sounddevice.query_devices(device, "input")
            rate = int(info["default_samplerate"])
            channels = min(2, int(info["max_input_channels"]))
            converter = Converter(rate, channels)

            def received(data, _frames, _time, _status) -> None:
                for block in converter.feed(data):
                    on_block(block)

            self._stream = sounddevice.InputStream(
                device=device, samplerate=rate, channels=channels, dtype="float32",
                blocksize=int(rate * 0.032), callback=received)
            self._stream.start()
            self.label = info["name"]
        except AudioError:
            raise
        except Exception as error:
            _log.warning("Microphone failed: %s", error)
            raise AudioError("Dash can't use the microphone.", _microphone_fix()) from error

    def stop(self) -> None:
        stream, self._stream = self._stream, None
        if stream is not None:
            stream.stop()
            stream.close()


def _microphone_fix() -> str:
    if sys.platform == "win32":
        return "Open Windows Settings, Privacy, Microphone and allow desktop apps."
    if sys.platform == "darwin":
        return "Open System Settings, Privacy & Security, Microphone and turn Dash on."
    return "Check that a microphone is connected."


class WindowsSystemSound(Source):
    """Records what the default speakers play, using the loopback built into Windows."""

    def __init__(self) -> None:
        self._audio = None
        self._stream = None
        self._speaker = ""
        self._lock = threading.Lock()
        self.label = "Computer sound"

    @staticmethod
    def _default_speaker(audio) -> dict:
        import pyaudiowpatch as wasapi

        host = audio.get_host_api_info_by_type(wasapi.paWASAPI)
        return audio.get_device_info_by_index(host["defaultOutputDevice"])

    def start(self, on_block: OnBlock) -> None:
        import pyaudiowpatch as wasapi

        try:
            self._audio = wasapi.PyAudio()
            speaker = self._default_speaker(self._audio)
            loopback = next(d for d in self._audio.get_loopback_device_info_generator()
                            if speaker["name"] in d["name"])
            rate, channels = int(loopback["defaultSampleRate"]), int(loopback["maxInputChannels"])
            converter = Converter(rate, channels)

            def received(data, _frames, _time, _status):
                for block in converter.feed(np.frombuffer(data, np.float32)):
                    on_block(block)
                return None, wasapi.paContinue

            self._stream = self._audio.open(
                format=wasapi.paFloat32, channels=channels, rate=rate, input=True,
                input_device_index=loopback["index"], frames_per_buffer=int(rate * 0.032),
                stream_callback=received)
            self._speaker = speaker["name"]
            self.label = speaker["name"]
        except Exception as error:
            _log.warning("System sound failed: %s", error)
            self.stop()
            raise AudioError("Dash can't hear this computer's sound.",
                             "Check that speakers or headphones are connected and turned on.") from error

    def moved(self) -> bool:
        import pyaudiowpatch as wasapi

        try:
            # A new handle is needed: an open one keeps reporting the old device list.
            with self._lock:
                probe = wasapi.PyAudio()
                try:
                    return self._default_speaker(probe)["name"] != self._speaker
                finally:
                    probe.terminate()
        except Exception:
            return False

    def stop(self) -> None:
        stream, self._stream = self._stream, None
        audio, self._audio = self._audio, None
        if stream is not None:
            stream.stop_stream()
            stream.close()
        if audio is not None:
            audio.terminate()


class MacSystemSound(Source):
    """System sound on macOS 13 and later, through ScreenCaptureKit."""

    label = "Computer sound"

    def __init__(self) -> None:
        self._capture = None
        self._stop = threading.Event()

    def start(self, on_block: OnBlock) -> None:
        from dash_app.system.mac_sound import SystemAudioCapture

        converters = {}
        self._stop.clear()
        self._capture = SystemAudioCapture()

        def received(samples: np.ndarray, rate: int) -> None:
            converter = converters.setdefault(rate, Converter(rate, 1))
            for block in converter.feed(samples):
                on_block(block)

        if not self._capture.start(on_block=received, stop_event=self._stop):
            raise AudioError(
                "Dash needs permission to hear this computer's sound.",
                "Open System Settings, Privacy & Security, Screen & System Audio Recording, "
                "turn Dash on, then open Dash again.", "permission")

    def stop(self) -> None:
        self._stop.set()
        capture, self._capture = self._capture, None
        if capture is not None:
            capture.stop()


def create(source: str, device: str) -> Source:
    if source == "mic":
        return Microphone()
    if source == "device":
        return Microphone(device)
    return MacSystemSound() if sys.platform == "darwin" else WindowsSystemSound()
