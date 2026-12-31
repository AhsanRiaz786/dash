"""System sound on macOS 13 and later, through ScreenCaptureKit.

Records everything the Mac plays without a virtual device or a change to the
sound output. It needs the Screen & System Audio Recording permission. Dash's
own sounds are left out. Samples are handed over as mono floats with their rate.
"""

from __future__ import annotations

import sys
import threading
import time
from typing import Callable, Optional, Tuple

import numpy as np

from dash_app.core import log, reports

_log = log.get("mac.sound")

_IS_MAC = sys.platform == "darwin"

# CoreAudio AudioStreamBasicDescription mFormatFlags bits we care about.
_kAudioFormatFlagIsFloat          = 0x1
_kAudioFormatFlagIsNonInterleaved = 0x20


# ---------------------------------------------------------------------------
# Availability
# ---------------------------------------------------------------------------

def capture_available() -> bool:
    """True on macOS with ScreenCaptureKit importable (macOS 13+ / pyobjc)."""
    if not _IS_MAC:
        return False
    try:
        import ScreenCaptureKit  # noqa: F401
        return True
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Dispatch queue (pyobjc has no libdispatch module — build one via ctypes and
# wrap the raw pointer as an ObjC OS_dispatch_queue object).
# ---------------------------------------------------------------------------

def _make_dispatch_queue(label: bytes):
    import ctypes
    import objc

    libc = ctypes.CDLL(None)
    libc.dispatch_queue_create.restype = ctypes.c_void_p
    libc.dispatch_queue_create.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    ptr = libc.dispatch_queue_create(label, None)
    return objc.objc_object(c_void_p=ptr)


# ---------------------------------------------------------------------------
# PCM extraction: audio CMSampleBuffer → mono float32
# ---------------------------------------------------------------------------

def _extract_mono(sample_buffer) -> Optional[Tuple[np.ndarray, int]]:
    """
    Extract PCM from an audio CMSampleBuffer and fold it to mono. Returns the
    samples and their rate, or None when the buffer carries no usable audio.
    """
    import CoreMedia as cm

    n = cm.CMSampleBufferGetNumSamples(sample_buffer)
    if not n:
        return None

    fmt = cm.CMSampleBufferGetFormatDescription(sample_buffer)
    if fmt is None:
        return None
    asbd = cm.CMAudioFormatDescriptionGetStreamBasicDescription(fmt)
    if asbd is None:
        return None

    # pyobjc may hand back the AudioStreamBasicDescription either as a struct
    # with named fields OR as a plain tuple in CoreAudio field order:
    #   (mSampleRate, mFormatID, mFormatFlags, mBytesPerPacket,
    #    mFramesPerPacket, mBytesPerFrame, mChannelsPerFrame, mBitsPerChannel, ...)
    # The live SCK stream returns the tuple form, so handle both.
    if hasattr(asbd, "mChannelsPerFrame"):
        sample_rate = float(asbd.mSampleRate)
        flags       = int(asbd.mFormatFlags)
        channels    = int(asbd.mChannelsPerFrame)
        bits        = int(asbd.mBitsPerChannel)
    else:
        sample_rate = float(asbd[0])
        flags       = int(asbd[2])
        channels    = int(asbd[6])
        bits        = int(asbd[7])

    channels        = channels or 1
    bits            = bits or 32
    src_sr          = int(round(sample_rate)) or 48000
    is_float        = bool(flags & _kAudioFormatFlagIsFloat)
    non_interleaved = bool(flags & _kAudioFormatFlagIsNonInterleaved)

    block = cm.CMSampleBufferGetDataBuffer(sample_buffer)
    if block is None:
        return None
    total = cm.CMBlockBufferGetDataLength(block)
    if not total:
        return None

    dest = bytearray(total)
    status, filled = cm.CMBlockBufferCopyDataBytes(block, 0, total, dest)
    if status != 0 or filled is None:
        return None

    # SCK audio is Float32; keep an int16 fallback for completeness.
    if is_float and bits == 32:
        samples = np.frombuffer(bytes(filled), dtype=np.float32).astype(np.float32)
    elif bits == 16:
        samples = np.frombuffer(bytes(filled), dtype=np.int16).astype(np.float32) / 32768.0
    else:
        samples = np.frombuffer(bytes(filled), dtype=np.float32).astype(np.float32)

    if samples.size == 0:
        return None

    # Fold multi-channel → mono.
    if channels > 1:
        if non_interleaved:
            # Planar: channels stored as concatenated blocks [c0...][c1...].
            per = samples.shape[0] // channels
            if per == 0:
                return None
            samples = samples[: per * channels].reshape(channels, per).mean(axis=0)
        else:
            # Interleaved: [c0 c1 c0 c1 ...].
            frames = samples.shape[0] // channels
            if frames == 0:
                return None
            samples = samples[: frames * channels].reshape(frames, channels).mean(axis=1)

    return samples.astype(np.float32), src_sr


# ---------------------------------------------------------------------------
# ObjC delegate classes (defined lazily / once — ObjC classes can't be
# re-registered, so memoize).
# ---------------------------------------------------------------------------
_CLASSES = None


def _make_classes():
    """Define (once) and return (SCKAudioOutput, SCKStreamDelegate) classes."""
    global _CLASSES
    if _CLASSES is not None:
        return _CLASSES

    import objc
    from Foundation import NSObject
    import ScreenCaptureKit as sck

    audio_type = int(sck.SCStreamOutputTypeAudio)

    class _SCKAudioOutput(NSObject):
        """SCStreamOutput — receives audio sample buffers on a background queue."""

        def initWithBlockCallback_(self, on_block):
            self = objc.super(_SCKAudioOutput, self).init()
            if self is None:
                return None
            self._on_block = on_block
            return self

        def _stream_didOutputSampleBuffer_ofType_(self, stream, sample_buffer, of_type):
            # Guard the WHOLE callback: a throwing sample handler must never kill
            # the stream.
            try:
                if int(of_type) != audio_type:
                    return  # ignore the (tiny/ignored) video buffers
                cb = getattr(self, "_on_block", None)
                if cb is None:
                    return
                extracted = _extract_mono(sample_buffer)
                if extracted is not None:
                    cb(*extracted)
            except Exception as e:  # noqa: BLE001
                _log.warning(f"sample-buffer callback error: {e}")

        # Explicit selector signature: void, self, _cmd, id stream,
        # CMSampleBufferRef, NSInteger type. The NSInteger ('q') for the type
        # argument is why we can't rely on pyobjc's default '@' encoding.
        stream_didOutputSampleBuffer_ofType_ = objc.selector(
            _stream_didOutputSampleBuffer_ofType_,
            selector=b"stream:didOutputSampleBuffer:ofType:",
            signature=b"v@:@^{opaqueCMSampleBuffer=}q",
        )

    class _SCKStreamDelegate(NSObject):
        """SCStreamDelegate — reports a stream that stops on its own."""

        def initWithCallback_(self, on_stop):
            self = objc.super(_SCKStreamDelegate, self).init()
            if self is None:
                return None
            self._on_stop = on_stop
            return self

        def stream_didStopWithError_(self, stream, error):
            try:
                _log.warning(f"Stream stopped with error: {error}")
                self._on_stop(stream, int(error.code()) if error is not None else 0)
            except Exception:  # noqa: BLE001
                pass

    _CLASSES = (_SCKAudioOutput, _SCKStreamDelegate)
    return _CLASSES


# ---------------------------------------------------------------------------
# Public capture backend
# ---------------------------------------------------------------------------

_PERMISSION_HINT = (
    "Screen Recording permission needed: grant it in System Settings, "
    "Privacy & Security, then restart."
)


def may_record() -> bool:
    """Whether Dash may hear and see the screen. macOS shows its own question for this only the first time."""
    import Quartz

    return bool(Quartz.CGPreflightScreenCaptureAccess() or Quartz.CGRequestScreenCaptureAccess())


_STOPPED_BY_PERSON = -3817  # SCStreamErrorUserStopped: "Stop Sharing" in the menu bar
_ATTEMPTS = 6               # restarts in a row without any sound before giving up


class SystemAudioCapture:
    """
    Feeds mono float32 samples and their rate to `on_block`.

    `stopped_by_person` and `lost` say why nothing arrives any more.
    """

    def __init__(self) -> None:
        self._stream = None
        self._output = None
        self._delegate = None
        self._queue = None
        self._on_block: Optional[Callable[[np.ndarray, int], None]] = None
        self._started = False
        # Auto-restart plumbing: SCK streams die with -3805 on long runs /
        # display changes / sleep-wake. A watchdog restarts them so the whole
        # interview stays covered.
        self._stop_event: Optional[threading.Event] = None
        self._stopping = False
        self._last_block_ts = 0.0
        self._arrived = False          # a block came in since the last start
        self.stopped_by_person = False
        self.lost = False

    # -- shareable content (async → sync with a run-loop pump + timeout) -----
    def _get_first_display(self, timeout: float = 5.0):
        import ScreenCaptureKit as sck
        import CoreFoundation as cf

        done = threading.Event()
        result: dict = {"content": None, "error": None}

        def _handler(content, error):
            result["content"] = content
            result["error"] = error
            done.set()

        sck.SCShareableContent.getShareableContentWithCompletionHandler_(_handler)

        # Pump the run loop while we wait — the completion handler may be
        # delivered via the current thread's run loop.
        deadline = time.monotonic() + timeout
        while not done.is_set() and time.monotonic() < deadline:
            cf.CFRunLoopRunInMode(cf.kCFRunLoopDefaultMode, 0.05, True)

        if not done.is_set():
            _log.warning("Timed out querying shareable content.")
            _log.warning(_PERMISSION_HINT)
            return None

        if result["error"] is not None:
            _log.warning(f"Shareable content error: {result['error']}")
            _log.warning(_PERMISSION_HINT)
            return None

        content = result["content"]
        displays = content.displays() if content is not None else None
        if not displays or len(displays) == 0:
            _log.warning("No displays available for capture.")
            _log.warning(_PERMISSION_HINT)
            return None

        return displays[0]

    def start(self, on_block: Callable[[np.ndarray, int], None], stop_event: threading.Event) -> bool:
        """
        Start SCK audio capture. Returns True on success, False (with a clear
        printed reason) otherwise. Also launches a watchdog that transparently
        restarts the stream if it dies mid-interview (SCK error -3805 etc.).
        """
        if not capture_available():
            _log.warning("ScreenCaptureKit unavailable (needs macOS 13+ with pyobjc).")
            return False

        self._stop_event = stop_event
        self._stopping = False

        # Wrap on_block so every delivered buffer refreshes the liveness clock.
        def _tracked(samples, rate):
            self._last_block_ts = time.monotonic()
            self._arrived = True
            on_block(samples, rate)

        self._on_block = _tracked
        self._last_block_ts = time.monotonic()

        if not self._build_and_start():
            return False

        watchdog = threading.Thread(
            target=self._watchdog_loop, daemon=True, name="SCKWatchdog"
        )
        watchdog.start()
        return True

    def _build_and_start(self) -> bool:
        """Build the SCStream and start it. Reusable for restarts."""
        import ScreenCaptureKit as sck
        import CoreMedia as cm

        display = self._get_first_display(timeout=5.0)
        if display is None:
            return False  # reason already printed

        try:
            OutputCls, DelegateCls = _make_classes()

            content_filter = sck.SCContentFilter.alloc().initWithDisplay_excludingWindows_(
                display, []
            )

            config = sck.SCStreamConfiguration.alloc().init()
            config.setCapturesAudio_(True)
            config.setSampleRate_(48000)
            config.setChannelCount_(1)
            # CRITICAL: never re-ingest Dash's own overlay/chime audio.
            try:
                config.setExcludesCurrentProcessAudio_(True)
            except Exception as e:  # noqa: BLE001
                _log.warning(f"excludesCurrentProcessAudio unsupported here: {e}")
            # SCK requires a video config even for audio-only capture — make it
            # as cheap as possible (2x2 @ ~1 fps) and ignore the video buffers.
            config.setWidth_(2)
            config.setHeight_(2)
            config.setMinimumFrameInterval_(cm.CMTimeMake(1, 1))  # ~1 fps

            self._delegate = DelegateCls.alloc().initWithCallback_(self._ended)
            stream = sck.SCStream.alloc().initWithFilter_configuration_delegate_(
                content_filter, config, self._delegate
            )
            if stream is None:
                _log.warning("Failed to create SCStream.")
                return False
            self._stream = stream

            self._output = OutputCls.alloc().initWithBlockCallback_(self._on_block)
            self._queue = _make_dispatch_queue(b"dash.sck.audio")

            ok, add_err = stream.addStreamOutput_type_sampleHandlerQueue_error_(
                self._output, sck.SCStreamOutputTypeAudio, self._queue, None
            )
            if not ok:
                _log.warning(f"addStreamOutput failed: {add_err}")
                return False

            # Start (async) — wait for completion so we can surface errors.
            started = threading.Event()
            start_err: dict = {}

            def _start_handler(error):
                if error is not None:
                    start_err["error"] = error
                started.set()

            stream.startCaptureWithCompletionHandler_(_start_handler)
            if not started.wait(timeout=10.0):
                _log.warning("startCapture timed out.")
                return False
            if start_err:
                _log.warning(f"startCapture failed: {start_err['error']}")
                _log.warning(_PERMISSION_HINT)
                return False
            if self._over():
                # Somebody pressed Stop while this was starting, so nothing may stay behind.
                stream.stopCaptureWithCompletionHandler_(lambda error: None)
                self._teardown_stream()
                return False

            self._started = True
            return True

        except Exception as e:  # noqa: BLE001
            _log.warning(f"Failed to start system-audio capture: {e}")
            reports.tell(e)
            _log.warning(_PERMISSION_HINT)
            return False

    # -- watchdog / auto-restart ---------------------------------------------
    def _watchdog_loop(self) -> None:
        """
        SCK delivers audio buffers continuously (even during silence), so a gap
        in delivery means the stream died. Restart it when that happens, a little
        later each time, until sound arrives, the app stops, or it is hopeless.
        """
        stall, tries = 3.0, 0
        while not self._over():
            self._stop_event.wait(min(1.0 + tries, 6.0))
            if self._over() or self.stopped_by_person:
                break
            if self._started and time.monotonic() - self._last_block_ts <= stall:
                tries = 0 if self._arrived else tries
                continue
            if tries >= _ATTEMPTS:
                _log.warning("Giving up after %d restarts.", tries)
                self.lost = True
                break
            tries += 1
            _log.warning("The stream died, restarting capture (attempt %d) ...", tries)
            self._restart()

    def _over(self) -> bool:
        return self._stopping or self._stop_event is None or self._stop_event.is_set()

    def _ended(self, stream, code: int) -> None:
        """The system ended the stream. Only the one in use counts."""
        if stream != self._stream:
            return
        self._started = False
        if code == _STOPPED_BY_PERSON:
            self.stopped_by_person = True

    def _restart(self) -> None:
        self._teardown_stream()
        # Brief settle before rebuilding (window-server connection recovery).
        time.sleep(0.4)
        if self._over():
            return
        self._arrived = False
        if self._build_and_start():
            self._last_block_ts = time.monotonic()
            _log.warning("Capture restarted")
        else:
            _log.warning("Restart attempt failed — watchdog will retry.")

    def _teardown_stream(self) -> None:
        """Best-effort teardown of a (possibly already-dead) stream."""
        stream = self._stream
        self._started = False
        if stream is not None:
            try:
                stream.stopCaptureWithCompletionHandler_(lambda error: None)
            except Exception:  # noqa: BLE001
                pass
        self._stream = None
        self._output = None
        self._delegate = None
        self._queue = None

    def stop(self) -> None:
        """Stop the stream cleanly and prevent watchdog restarts."""
        self._stopping = True
        stream = self._stream
        if stream is None:
            self._started = False
            return
        try:
            done = threading.Event()

            def _stop_handler(error):
                if error is not None:
                    _log.warning(f"stopCapture error: {error}")
                done.set()

            stream.stopCaptureWithCompletionHandler_(_stop_handler)
            done.wait(timeout=5.0)
        except Exception as e:  # noqa: BLE001
            _log.warning(f"stop() error: {e}")
        finally:
            self._started = False
            self._stream = None
            self._output = None
            self._delegate = None
            self._queue = None
