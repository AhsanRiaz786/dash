"""Where Dash listens: a microphone, or the sound the computer is playing."""

from __future__ import annotations

import ctypes.util
import os
import sys
import threading
from typing import Callable, List, Optional

import numpy as np

from dash_app.core import log, reports
from dash_app.engine.sound import Converter
from dash_app.system import desktop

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
    steady = False  # True when blocks keep coming in silence, so a gap means the device is gone

    def start(self, on_block: OnBlock) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    def moved(self) -> bool:
        """True when the system switched to another device and we should follow."""
        return False

    def trouble(self) -> Optional[AudioError]:
        """Why nothing can arrive any more, if that is so."""
        return None


_finding = threading.Lock()


def sound_library():
    """The one that came with Dash. By itself it would first take any `portaudio` that lies in the PATH."""
    with _finding:
        if "sounddevice" not in sys.modules:
            if desktop.LINUX:
                # Linux wheels of sounddevice do not bundle PortAudio; use the system library
                # and fall back to a copy bundled in sys._MEIPASS when packaged.
                orig_find = ctypes.util.find_library

                def _linux_find(name: str) -> Optional[str]:
                    found = orig_find(name)
                    if found:
                        return found
                    if name == "portaudio":
                        meipass = getattr(sys, "_MEIPASS", "")
                        if meipass:
                            candidate = os.path.join(meipass, "libportaudio.so.2")
                            if os.path.exists(candidate):
                                return candidate
                    return None

                ctypes.util.find_library = _linux_find
                try:
                    import sounddevice
                finally:
                    ctypes.util.find_library = orig_find
            else:
                find, ctypes.util.find_library = ctypes.util.find_library, lambda _name: None
                try:
                    import sounddevice
                finally:
                    ctypes.util.find_library = find
        import sounddevice
        return sounddevice


_devices = threading.Lock()
_open = 0  # microphones in use right now
_LINUX_NOISE = ("sysdefault", "dmix", "dsnoop", "lavrate", "samplerate", "speexrate", "upmix", "vdownmix", "spdif", "iec958", "hdmi", "front", "surround")


def _look_again() -> None:
    """The sound library reads the devices once. Read them again while none is in use."""
    sounddevice = sound_library()

    if not _open:
        sounddevice._terminate()
        sounddevice._initialize()


def microphones() -> List[str]:
    """Names of the inputs people would recognise, without duplicates."""
    try:
        sounddevice = sound_library()
        with _devices:
            _look_again()
            hosts = sounddevice.query_hostapis()
            devices = sounddevice.query_devices()
        preferred = next((h for h in hosts if "WASAPI" in h["name"]), hosts[0]) if hosts else None
    except Exception as error:
        _log.warning("Could not list microphones: %s", type(error).__name__)
        reports.tell(error)
        return []
    names = [devices[i]["name"] for i in (preferred["devices"] if preferred else [])
             if devices[i]["max_input_channels"] > 0]
    if desktop.LINUX:
        cleaned = [n for n in names if not n.lower().startswith(_LINUX_NOISE)]
        names = cleaned or names
    return list(dict.fromkeys(names))


class Microphone(Source):
    steady = True

    def __init__(self, name: str = "") -> None:
        self._name = name
        self._stream = None
        self._used = ""
        self.label = name or "Default microphone"

    def _device(self) -> Optional[int]:
        sounddevice = sound_library()

        if not self._name:
            return None
        wanted = self._name.lower()
        for index, device in enumerate(sounddevice.query_devices()):
            if device["max_input_channels"] > 0 and wanted in device["name"].lower():
                return index
        raise AudioError(f"“{self._name}” is not connected.",
                         "Plug it in, or choose another microphone in Settings, Listening.")

    def start(self, on_block: OnBlock) -> None:
        global _open
        # A Mac hands out silence instead of an error when the microphone is not allowed.
        if not desktop.permissions().get("microphone", True):
            raise AudioError("Dash is not allowed to use the microphone.", desktop.MICROPHONE_FIX,
                             "permission")
        try:
            sounddevice = sound_library()
            with _devices:
                _look_again()
                device = self._device()
                try:
                    info = sounddevice.query_devices(device, "input")
                except (ValueError, sounddevice.PortAudioError) as error:
                    raise AudioError("No microphone is connected.",
                                     "Plug one in, then try again.") from error
                rate = int(info["default_samplerate"])
                channels = min(2, int(info["max_input_channels"]))
                converter = Converter(rate, channels)

                def received(data, _frames, _time, _status) -> None:
                    for block in converter.feed(data):
                        on_block(block)

                stream = sounddevice.InputStream(
                    device=device, samplerate=rate, channels=channels, dtype="float32",
                    blocksize=int(rate * 0.032), callback=received)
                try:
                    stream.start()
                except Exception:
                    stream.close()
                    raise
                self._stream, _open = stream, _open + 1
            self.label = info["name"]
            self._used = "" if self._name else desktop.default_sound("input")
        except AudioError:
            raise
        except Exception as error:
            _log.warning("Microphone failed: %s", error)
            reports.tell(error)
            raise AudioError("Dash can't use the microphone.", desktop.MICROPHONE_FIX) from error

    def moved(self) -> bool:
        now = desktop.default_sound("input") if self._used else ""
        return bool(now) and now != self._used

    def stop(self) -> None:
        global _open
        with _devices:
            stream, self._stream = self._stream, None
            if stream is None:
                return
            _open -= 1
            try:
                stream.stop()
                stream.close()
            except Exception as error:  # the device was pulled out
                _log.warning("The microphone was already gone: %s", error)


class WindowsSystemSound(Source):
    """Records what the default speakers play, using the loopback built into Windows."""

    def __init__(self) -> None:
        self._audio = None
        self._stream = None
        self._speaker = ""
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
            self._speaker = desktop.default_sound("output")
            self.label = speaker["name"]
        except Exception as error:
            _log.warning("System sound failed: %s", error)
            reports.tell(error)
            self.stop()
            raise AudioError("Dash can't hear this computer's sound.",
                             "Check that speakers or headphones are connected and turned on.") from error

    def moved(self) -> bool:
        now = desktop.default_sound("output")
        return bool(now) and now != self._speaker

    def trouble(self) -> Optional[AudioError]:
        if self._speaker and not desktop.default_sound("output"):
            return AudioError("The speakers or headphones are gone.",
                              "Connect them again, then press Start listening.")
        return None

    def stop(self) -> None:
        stream, self._stream = self._stream, None
        audio, self._audio = self._audio, None
        if stream is not None:
            try:
                stream.stop_stream()
                stream.close()
            except OSError as error:  # the device was pulled out
                _log.warning("The speakers were already gone: %s", error)
        if audio is not None:
            audio.terminate()


class MacSystemSound(Source):
    """System sound on macOS 13 and later, through ScreenCaptureKit."""

    label = "Computer sound"

    def __init__(self) -> None:
        self._capture = None
        self._stop = threading.Event()

    def start(self, on_block: OnBlock) -> None:
        from dash_app.system.mac_sound import SystemAudioCapture, may_record

        refused = AudioError(
            "Dash needs permission to hear this computer's sound.",
            "Open System Settings, Privacy & Security, Screen & System Audio Recording, "
            "turn Dash on, then open Dash again.", "permission")
        if not may_record():  # going on anyway would bring up the same question at every start
            raise refused
        converters = {}
        self._stop.clear()
        self._capture = SystemAudioCapture()

        def received(samples: np.ndarray, rate: int) -> None:
            converter = converters.setdefault(rate, Converter(rate, 1))
            for block in converter.feed(samples):
                on_block(block)

        if not self._capture.start(on_block=received, stop_event=self._stop):
            raise refused

    def trouble(self) -> Optional[AudioError]:
        if self._capture is not None and self._capture.stopped_by_person:
            return AudioError("Listening was stopped from the menu bar.",
                              "Press Start listening to go on.")
        if self._capture is not None and self._capture.lost:
            return AudioError("Dash lost this computer's sound.",
                              "Press Start listening. If it does not come back, open Dash again.")
        return None

    def stop(self) -> None:
        self._stop.set()
        capture, self._capture = self._capture, None
        if capture is not None:
            capture.stop()


class LinuxSystemSound(Source):
    """System sound on Linux through PulseAudio or PipeWire monitor streams."""

    label = "Computer sound"

    def __init__(self) -> None:
        self._capture = None
        self._stop = threading.Event()
        self._sink = ""

    def start(self, on_block: OnBlock) -> None:
        from dash_app.system.linux_sound import SystemAudioCapture, capture_available

        unavailable = AudioError(
            "Dash can't hear this computer's sound.",
            "Make sure PipeWire or PulseAudio is running and speakers or headphones are connected.",
        )
        if not capture_available():
            raise unavailable
        converters = {}
        self._stop.clear()
        self._capture = SystemAudioCapture()

        def received(samples: np.ndarray, rate: int) -> None:
            converter = converters.setdefault(rate, Converter(rate, 1))
            for block in converter.feed(samples):
                on_block(block)

        if not self._capture.start(on_block=received, stop_event=self._stop):
            self._capture = None
            raise unavailable
        self._sink = self._capture.sink_name
        if self._sink:
            self.label = self._sink

    def moved(self) -> bool:
        if not self._sink:
            return False
        now = desktop.default_sound("output")
        return bool(now) and now != self._sink

    def trouble(self) -> Optional[AudioError]:
        if self._capture is not None and self._capture.lost:
            return AudioError(
                "Dash lost this computer's sound.",
                "Press Start listening. If it does not come back, check PipeWire or PulseAudio.",
            )
        return None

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
    if desktop.MAC:
        return MacSystemSound()
    if desktop.LINUX:
        return LinuxSystemSound()
    return WindowsSystemSound()
