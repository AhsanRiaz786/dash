"""System sound capture on Linux through PulseAudio or PipeWire (`libpulse.so.0`)."""

from __future__ import annotations

import ctypes
import os
import sys
import time
from typing import Callable, List, Optional

import numpy as np

from dash_app.core import log

_log = log.get("audio")

_RATE = 16_000
_CHANNELS = 1
_BLOCK = 512

_PA_SAMPLE_FLOAT32LE = 5
_PA_CONTEXT_READY = 4
_PA_CONTEXT_FAILED = 5
_PA_CONTEXT_TERMINATED = 6
_PA_CONTEXT_NOAUTOSPAWN = 1
_PA_STREAM_READY = 2
_PA_STREAM_FAILED = 3
_PA_STREAM_TERMINATED = 4
_PA_STREAM_ADJUST_LATENCY = 0x2000
_PA_INVALID_INDEX = 0xFFFFFFFF


class _PaSampleSpec(ctypes.Structure):
    _fields_ = [
        ("format", ctypes.c_int),
        ("rate", ctypes.c_uint32),
        ("channels", ctypes.c_uint8),
    ]


class _PaServerInfo(ctypes.Structure):
    _fields_ = [
        ("user_name", ctypes.c_char_p),
        ("host_name", ctypes.c_char_p),
        ("server_version", ctypes.c_char_p),
        ("server_name", ctypes.c_char_p),
        ("sample_spec", _PaSampleSpec),
        ("default_sink_name", ctypes.c_char_p),
        ("default_source_name", ctypes.c_char_p),
        ("cookie", ctypes.c_uint32),
    ]


class _PaBufferAttr(ctypes.Structure):
    _fields_ = [
        ("maxlength", ctypes.c_uint32),
        ("tlength", ctypes.c_uint32),
        ("prebuf", ctypes.c_uint32),
        ("minreq", ctypes.c_uint32),
        ("fragsize", ctypes.c_uint32),
    ]


class _PaChannelMap(ctypes.Structure):
    _fields_ = [
        ("channels", ctypes.c_uint8),
        ("map", ctypes.c_int * 32),
    ]


class _PaCVolume(ctypes.Structure):
    _fields_ = [
        ("channels", ctypes.c_uint8),
        ("values", ctypes.c_uint32 * 32),
    ]


class _PaSourceOutputInfo(ctypes.Structure):
    _fields_ = [
        ("index", ctypes.c_uint32),
        ("name", ctypes.c_char_p),
        ("owner_module", ctypes.c_uint32),
        ("client", ctypes.c_uint32),
        ("source", ctypes.c_uint32),
        ("sample_spec", _PaSampleSpec),
        ("channel_map", _PaChannelMap),
        ("buffer_usec", ctypes.c_uint64),
        ("source_usec", ctypes.c_uint64),
        ("resample_method", ctypes.c_char_p),
        ("driver", ctypes.c_char_p),
        ("proplist", ctypes.c_void_p),
        ("corked", ctypes.c_int),
        ("volume", _PaCVolume),
        ("mute", ctypes.c_int),
        ("has_volume", ctypes.c_int),
        ("volume_writable", ctypes.c_int),
        ("format", ctypes.c_void_p),
    ]


_CTX_NOTIFY_CB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)
_STREAM_NOTIFY_CB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p)
_STREAM_REQ_CB = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p)
_SERVER_INFO_CB = ctypes.CFUNCTYPE(
    None, ctypes.c_void_p, ctypes.POINTER(_PaServerInfo), ctypes.c_void_p
)
_SOURCE_OUTPUT_CB = ctypes.CFUNCTYPE(
    None, ctypes.c_void_p, ctypes.POINTER(_PaSourceOutputInfo), ctypes.c_int, ctypes.c_void_p
)


def _load_libpulse():
    lib = ctypes.CDLL("libpulse.so.0")
    lib.pa_threaded_mainloop_new.restype = ctypes.c_void_p
    lib.pa_threaded_mainloop_get_api.argtypes = (ctypes.c_void_p,)
    lib.pa_threaded_mainloop_get_api.restype = ctypes.c_void_p
    lib.pa_threaded_mainloop_start.argtypes = (ctypes.c_void_p,)
    lib.pa_threaded_mainloop_stop.argtypes = (ctypes.c_void_p,)
    lib.pa_threaded_mainloop_free.argtypes = (ctypes.c_void_p,)
    lib.pa_threaded_mainloop_lock.argtypes = (ctypes.c_void_p,)
    lib.pa_threaded_mainloop_unlock.argtypes = (ctypes.c_void_p,)
    lib.pa_threaded_mainloop_wait.argtypes = (ctypes.c_void_p,)
    lib.pa_threaded_mainloop_signal.argtypes = (ctypes.c_void_p, ctypes.c_int)

    lib.pa_context_new.argtypes = (ctypes.c_void_p, ctypes.c_char_p)
    lib.pa_context_new.restype = ctypes.c_void_p
    lib.pa_context_set_state_callback.argtypes = (ctypes.c_void_p, _CTX_NOTIFY_CB, ctypes.c_void_p)
    lib.pa_context_connect.argtypes = (ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    lib.pa_context_get_state.argtypes = (ctypes.c_void_p,)
    lib.pa_context_get_server_info.argtypes = (ctypes.c_void_p, _SERVER_INFO_CB, ctypes.c_void_p)
    lib.pa_context_get_server_info.restype = ctypes.c_void_p
    lib.pa_context_get_source_output_info_list.argtypes = (ctypes.c_void_p, _SOURCE_OUTPUT_CB, ctypes.c_void_p)
    lib.pa_context_get_source_output_info_list.restype = ctypes.c_void_p
    lib.pa_context_disconnect.argtypes = (ctypes.c_void_p,)
    lib.pa_context_unref.argtypes = (ctypes.c_void_p,)

    lib.pa_proplist_gets.argtypes = (ctypes.c_void_p, ctypes.c_char_p)
    lib.pa_proplist_gets.restype = ctypes.c_char_p

    lib.pa_operation_get_state.argtypes = (ctypes.c_void_p,)
    lib.pa_operation_cancel.argtypes = (ctypes.c_void_p,)
    lib.pa_operation_unref.argtypes = (ctypes.c_void_p,)

    lib.pa_stream_new.argtypes = (
        ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(_PaSampleSpec), ctypes.c_void_p
    )
    lib.pa_stream_new.restype = ctypes.c_void_p
    lib.pa_stream_set_state_callback.argtypes = (ctypes.c_void_p, _STREAM_NOTIFY_CB, ctypes.c_void_p)
    lib.pa_stream_set_read_callback.argtypes = (ctypes.c_void_p, _STREAM_REQ_CB, ctypes.c_void_p)
    lib.pa_stream_connect_record.argtypes = (
        ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(_PaBufferAttr), ctypes.c_int
    )
    lib.pa_stream_get_state.argtypes = (ctypes.c_void_p,)
    lib.pa_stream_peek.argtypes = (
        ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(ctypes.c_size_t)
    )
    lib.pa_stream_drop.argtypes = (ctypes.c_void_p,)
    lib.pa_stream_disconnect.argtypes = (ctypes.c_void_p,)
    lib.pa_stream_unref.argtypes = (ctypes.c_void_p,)
    return lib


def capture_available() -> bool:
    """True when `libpulse.so.0` can be loaded with the symbols Dash needs."""
    if not sys.platform.startswith("linux"):
        return False
    try:
        lib = _load_libpulse()
        return hasattr(lib, "pa_threaded_mainloop_new") and hasattr(lib, "pa_stream_new")
    except OSError:
        return False


def _pause(lib, ml) -> None:
    """Let the sound thread work for a moment. Waiting for its signal would have no time limit."""
    lib.pa_threaded_mainloop_unlock(ml)
    time.sleep(0.005)
    lib.pa_threaded_mainloop_lock(ml)


def _stop_pulse(lib, ml, ctx, stream=None) -> None:
    """Detach callbacks, disconnect and unlock BEFORE stopping the threaded mainloop."""
    if ml is None:
        return
    lib.pa_threaded_mainloop_lock(ml)
    if stream is not None:
        lib.pa_stream_set_state_callback(stream, _STREAM_NOTIFY_CB(), None)
        lib.pa_stream_set_read_callback(stream, _STREAM_REQ_CB(), None)
        lib.pa_stream_disconnect(stream)
        lib.pa_stream_unref(stream)
    if ctx is not None:
        lib.pa_context_set_state_callback(ctx, _CTX_NOTIFY_CB(), None)
        lib.pa_context_disconnect(ctx)
        lib.pa_context_unref(ctx)
    lib.pa_threaded_mainloop_unlock(ml)
    lib.pa_threaded_mainloop_stop(ml)
    lib.pa_threaded_mainloop_free(ml)


def _query_server_info(lib, ml, ctx, timeout: float) -> Optional[tuple]:
    """Return `(default_sink, default_source)` from a ready context while unlocked."""
    found = {}

    def on_info(_c, info_ptr, _userdata) -> None:
        if info_ptr:
            info = info_ptr.contents
            found["sink"] = info.default_sink_name.decode("utf-8", "ignore") if info.default_sink_name else ""
            found["source"] = info.default_source_name.decode("utf-8", "ignore") if info.default_source_name else ""
        else:
            found["sink"] = ""
            found["source"] = ""
        lib.pa_threaded_mainloop_signal(ml, 0)

    cb = _SERVER_INFO_CB(on_info)
    lib.pa_threaded_mainloop_lock(ml)
    op = None
    try:
        op = lib.pa_context_get_server_info(ctx, cb, None)
        if not op:
            return None
        deadline = time.monotonic() + timeout
        while "sink" not in found and time.monotonic() < deadline:
            state = lib.pa_context_get_state(ctx)
            if state in (_PA_CONTEXT_FAILED, _PA_CONTEXT_TERMINATED):
                return None
            _pause(lib, ml)
        return (found["sink"], found["source"]) if "sink" in found else None
    finally:
        if op:
            lib.pa_operation_cancel(op)  # a late answer must not reach a callback that is gone
            lib.pa_operation_unref(op)
        lib.pa_threaded_mainloop_unlock(ml)


def default_device(kind: str, timeout: float = 1.0) -> str:
    """Return the PulseAudio/PipeWire default sink ('output') or source ('input') name."""
    if not sys.platform.startswith("linux"):
        return ""
    try:
        lib = _load_libpulse()
    except OSError:
        return ""
    ml = lib.pa_threaded_mainloop_new()
    if not ml:
        return ""
    ctx = None
    started = False
    try:
        api = lib.pa_threaded_mainloop_get_api(ml)
        ctx = lib.pa_context_new(api, b"Dash")
        if not ctx:
            lib.pa_threaded_mainloop_free(ml)
            return ""

        def on_ctx(_c, _userdata) -> None:
            lib.pa_threaded_mainloop_signal(ml, 0)

        cb = _CTX_NOTIFY_CB(on_ctx)
        lib.pa_context_set_state_callback(ctx, cb, None)
        lib.pa_threaded_mainloop_lock(ml)
        if lib.pa_context_connect(ctx, None, _PA_CONTEXT_NOAUTOSPAWN, None) < 0:
            lib.pa_threaded_mainloop_unlock(ml)
            _stop_pulse(lib, ml, ctx)
            return ""
        if lib.pa_threaded_mainloop_start(ml) < 0:
            lib.pa_threaded_mainloop_unlock(ml)
            lib.pa_context_disconnect(ctx)
            lib.pa_context_unref(ctx)
            lib.pa_threaded_mainloop_free(ml)
            return ""
        started = True
        deadline = time.monotonic() + timeout
        ready = False
        while time.monotonic() < deadline:
            state = lib.pa_context_get_state(ctx)
            if state == _PA_CONTEXT_READY:
                ready = True
                break
            if state in (_PA_CONTEXT_FAILED, _PA_CONTEXT_TERMINATED):
                break
            _pause(lib, ml)
        lib.pa_threaded_mainloop_unlock(ml)
        if not ready:
            return ""
        info = _query_server_info(lib, ml, ctx, timeout)
        if not info:
            return ""
        return info[1] if kind == "input" else info[0]
    except Exception as error:
        _log.debug("Could not read default PulseAudio device: %s", error)
        return ""
    finally:
        if started:
            _stop_pulse(lib, ml, ctx)


def recording_clients(timeout: float = 0.5) -> Optional[List[str]]:
    """Return process binary names with active PulseAudio/PipeWire capture streams, or None if unavailable."""
    if not sys.platform.startswith("linux"):
        return None
    try:
        lib = _load_libpulse()
    except OSError:
        return None
    ml = lib.pa_threaded_mainloop_new()
    if not ml:
        return None
    ctx = None
    started = False
    mine = str(os.getpid())
    try:
        api = lib.pa_threaded_mainloop_get_api(ml)
        ctx = lib.pa_context_new(api, b"Dash")
        if not ctx:
            lib.pa_threaded_mainloop_free(ml)
            return None

        def on_ctx(_c, _userdata) -> None:
            lib.pa_threaded_mainloop_signal(ml, 0)

        cb = _CTX_NOTIFY_CB(on_ctx)
        lib.pa_context_set_state_callback(ctx, cb, None)
        lib.pa_threaded_mainloop_lock(ml)
        if lib.pa_context_connect(ctx, None, _PA_CONTEXT_NOAUTOSPAWN, None) < 0:
            lib.pa_threaded_mainloop_unlock(ml)
            _stop_pulse(lib, ml, ctx)
            return None
        if lib.pa_threaded_mainloop_start(ml) < 0:
            lib.pa_threaded_mainloop_unlock(ml)
            lib.pa_context_disconnect(ctx)
            lib.pa_context_unref(ctx)
            lib.pa_threaded_mainloop_free(ml)
            return None
        started = True
        deadline = time.monotonic() + timeout
        ready = False
        while time.monotonic() < deadline:
            state = lib.pa_context_get_state(ctx)
            if state == _PA_CONTEXT_READY:
                ready = True
                break
            if state in (_PA_CONTEXT_FAILED, _PA_CONTEXT_TERMINATED):
                break
            _pause(lib, ml)
        if not ready:
            lib.pa_threaded_mainloop_unlock(ml)
            return None

        found: List[str] = []
        done = False

        def on_output(_c, info_ptr, eol, _userdata) -> None:
            nonlocal done
            if eol:
                done = True
                lib.pa_threaded_mainloop_signal(ml, 0)
                return
            if not info_ptr:
                return
            info = info_ptr.contents
            if info.corked or not info.proplist:
                return
            pid_raw = lib.pa_proplist_gets(info.proplist, b"application.process.id")
            if pid_raw and pid_raw.decode("utf-8", "ignore") == mine:
                return
            binary = lib.pa_proplist_gets(info.proplist, b"application.process.binary")
            app = lib.pa_proplist_gets(info.proplist, b"application.name")
            name = (binary or app or b"").decode("utf-8", "ignore").strip()
            if name:
                found.append(name)

        out_cb = _SOURCE_OUTPUT_CB(on_output)
        op = lib.pa_context_get_source_output_info_list(ctx, out_cb, None)
        try:
            if op:
                deadline = time.monotonic() + timeout
                while not done and time.monotonic() < deadline:
                    state = lib.pa_context_get_state(ctx)
                    if state in (_PA_CONTEXT_FAILED, _PA_CONTEXT_TERMINATED):
                        break
                    _pause(lib, ml)
        finally:
            if op:
                lib.pa_operation_cancel(op)
                lib.pa_operation_unref(op)
            lib.pa_threaded_mainloop_unlock(ml)
        return found if done else None
    except Exception as error:
        _log.debug("Could not list PulseAudio recording clients: %s", error)
        return None
    finally:
        if started:
            _stop_pulse(lib, ml, ctx)


class SystemAudioCapture:
    """Async monitor-source capture using PulseAudio's threaded mainloop."""

    def __init__(self) -> None:
        self._lib = None
        self._ml = None
        self._ctx = None
        self._stream = None
        self._on_audio: Optional[Callable[[np.ndarray, int], None]] = None
        self._ctx_cb = None
        self._stream_cb = None
        self._read_cb = None
        self.sink_name = ""
        self.lost = False
        self._started = False

    def _on_ctx_state(self, _ctx, _userdata) -> None:
        state = self._lib.pa_context_get_state(self._ctx)
        if self._started and state in (_PA_CONTEXT_FAILED, _PA_CONTEXT_TERMINATED):
            self.lost = True
        self._lib.pa_threaded_mainloop_signal(self._ml, 0)

    def _on_stream_state(self, _stream, _userdata) -> None:
        state = self._lib.pa_stream_get_state(self._stream)
        if self._started and state in (_PA_STREAM_FAILED, _PA_STREAM_TERMINATED):
            self.lost = True
        self._lib.pa_threaded_mainloop_signal(self._ml, 0)

    def _on_read(self, stream, _length: int, _userdata) -> None:
        while True:
            data = ctypes.c_void_p()
            size = ctypes.c_size_t(0)
            if self._lib.pa_stream_peek(stream, ctypes.byref(data), ctypes.byref(size)) < 0:
                return
            nbytes = int(size.value)
            if nbytes == 0:
                return
            try:
                if data.value and self._on_audio is not None:
                    raw = ctypes.string_at(data.value, nbytes)
                    usable = len(raw) - (len(raw) % 4)
                    if usable > 0:
                        samples = np.frombuffer(raw[:usable], dtype=np.float32).copy()
                        self._on_audio(samples, _RATE)
            finally:
                # PulseAudio requires pa_stream_drop even when data is NULL (a silence hole).
                self._lib.pa_stream_drop(stream)

    def start(self, on_block: Callable[[np.ndarray, int], None], timeout: float = 5.0) -> bool:
        self.stop()
        self.lost = False
        self._started = False
        self._on_audio = on_block
        try:
            lib = _load_libpulse()
        except OSError as error:
            _log.warning("libpulse.so.0 unavailable: %s", error)
            return False
        self._lib = lib
        ml = lib.pa_threaded_mainloop_new()
        if not ml:
            return False
        self._ml = ml
        api = lib.pa_threaded_mainloop_get_api(ml)
        ctx = lib.pa_context_new(api, b"Dash")
        if not ctx:
            lib.pa_threaded_mainloop_free(ml)
            self._ml = None
            return False
        self._ctx = ctx
        # Keep CFUNCTYPE callbacks referenced on self to prevent garbage collection.
        self._ctx_cb = _CTX_NOTIFY_CB(self._on_ctx_state)
        self._stream_cb = _STREAM_NOTIFY_CB(self._on_stream_state)
        self._read_cb = _STREAM_REQ_CB(self._on_read)
        lib.pa_context_set_state_callback(ctx, self._ctx_cb, None)

        lib.pa_threaded_mainloop_lock(ml)
        if lib.pa_context_connect(ctx, None, _PA_CONTEXT_NOAUTOSPAWN, None) < 0:
            lib.pa_threaded_mainloop_unlock(ml)
            lib.pa_context_unref(ctx)
            lib.pa_threaded_mainloop_free(ml)
            self._ctx = self._ml = None
            return False
        if lib.pa_threaded_mainloop_start(ml) < 0:
            lib.pa_threaded_mainloop_unlock(ml)
            lib.pa_context_disconnect(ctx)
            lib.pa_context_unref(ctx)
            lib.pa_threaded_mainloop_free(ml)
            self._ctx = self._ml = None
            return False

        deadline = time.monotonic() + timeout
        ready = False
        while time.monotonic() < deadline:
            state = lib.pa_context_get_state(ctx)
            if state == _PA_CONTEXT_READY:
                ready = True
                break
            if state in (_PA_CONTEXT_FAILED, _PA_CONTEXT_TERMINATED):
                break
            _pause(lib, ml)
        lib.pa_threaded_mainloop_unlock(ml)
        if not ready:
            self.stop()
            return False

        info = _query_server_info(lib, ml, ctx, 1.5)
        self.sink_name = info[0] if info else ""
        source_name = f"{self.sink_name}.monitor" if self.sink_name else "@DEFAULT_MONITOR@"

        spec = _PaSampleSpec(_PA_SAMPLE_FLOAT32LE, _RATE, _CHANNELS)
        attr = _PaBufferAttr(
            _PA_INVALID_INDEX, _PA_INVALID_INDEX, _PA_INVALID_INDEX, _PA_INVALID_INDEX, _BLOCK * 4
        )
        lib.pa_threaded_mainloop_lock(ml)
        stream = lib.pa_stream_new(ctx, b"Dash monitor", ctypes.byref(spec), None)
        if not stream:
            lib.pa_threaded_mainloop_unlock(ml)
            self.stop()
            return False
        self._stream = stream
        lib.pa_stream_set_state_callback(stream, self._stream_cb, None)
        lib.pa_stream_set_read_callback(stream, self._read_cb, None)
        if lib.pa_stream_connect_record(
            stream, source_name.encode("utf-8"), ctypes.byref(attr), _PA_STREAM_ADJUST_LATENCY
        ) < 0:
            lib.pa_threaded_mainloop_unlock(ml)
            self.stop()
            return False

        stream_ready = False
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            state = lib.pa_stream_get_state(stream)
            if state == _PA_STREAM_READY:
                stream_ready = True
                break
            if state in (_PA_STREAM_FAILED, _PA_STREAM_TERMINATED):
                break
            _pause(lib, ml)
        self._started = stream_ready
        lib.pa_threaded_mainloop_unlock(ml)
        if not stream_ready:
            self.stop()
            return False
        return True

    def stop(self) -> None:
        self._started = False
        ml, self._ml = self._ml, None
        ctx, self._ctx = self._ctx, None
        stream, self._stream = self._stream, None
        lib = self._lib
        self._on_audio = None
        if lib is not None and ml is not None:
            _stop_pulse(lib, ml, ctx, stream)
        self._ctx_cb = None
        self._stream_cb = None
        self._read_cb = None
