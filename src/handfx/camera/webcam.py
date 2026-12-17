"""Webcam capture and device lifecycle.

This module owns the OpenCV ``VideoCapture`` object: it opens the device,
returns frames, measures capture FPS and guarantees release. It knows
nothing about gestures or 3D scene state.
"""

from __future__ import annotations

import logging
import sys
from types import TracebackType

import cv2
import numpy as np

from handfx.config import APP_CONFIG
from handfx.utils.fps import FpsMeter

log = logging.getLogger(__name__)

# Consecutive failed reads tolerated before the stream is considered dead.
MAX_CONSECUTIVE_READ_FAILURES = 30

_BACKEND_NAMES = {
    cv2.CAP_DSHOW: "DirectShow",
    cv2.CAP_MSMF: "MediaFoundation",
    cv2.CAP_ANY: "default",
}


class CameraError(RuntimeError):
    """Raised when the camera device cannot be opened."""


def _backend_candidates(name: str) -> list[int]:
    """Resolve the configured backend name to OpenCV backend ids to try."""
    if sys.platform != "win32":
        return [cv2.CAP_ANY]
    preferred = {
        "dshow": cv2.CAP_DSHOW,
        "msmf": cv2.CAP_MSMF,
        "any": cv2.CAP_ANY,
    }
    if name in preferred:
        return [preferred[name]]
    # "auto": DirectShow opens fastest on Windows; fall back to the default backend.
    return [cv2.CAP_DSHOW, cv2.CAP_ANY]


class Webcam:
    """Owns an OpenCV capture device and guarantees its release.

    ``read()`` never raises on stream errors; it reports failure and closes
    the stream after too many consecutive failures. ``open()`` raises
    :class:`CameraError` with an actionable message when the device is
    unavailable.
    """

    def __init__(
        self,
        index: int | None = None,
        width: int | None = None,
        height: int | None = None,
        backend: str | None = None,
    ) -> None:
        camera = APP_CONFIG["camera"]
        self.index = camera["index"] if index is None else index
        self.requested_width = camera["width"] if width is None else width
        self.requested_height = camera["height"] if height is None else height
        self.backend = camera["backend"] if backend is None else backend
        self._cap: cv2.VideoCapture | None = None
        self._backend_name = "unknown"
        self._fps = FpsMeter()
        self._failed_reads = 0

    # -- lifecycle -------------------------------------------------------

    def open(self) -> None:
        """Open the device, raising :class:`CameraError` if unavailable."""
        if self._cap is not None and self._cap.isOpened():
            return
        for backend_id in _backend_candidates(self.backend):
            cap = cv2.VideoCapture(self.index, backend_id)
            if cap.isOpened():
                self._cap = cap
                self._backend_name = _BACKEND_NAMES.get(backend_id, str(backend_id))
                break
            cap.release()
        if self._cap is None:
            raise CameraError(
                f"Camera {self.index} could not be opened. Check that it is "
                "connected, not in use by another application, and allowed "
                "in Windows camera privacy settings."
            )
        self._configure_stream()

    def _configure_stream(self) -> None:
        assert self._cap is not None
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.requested_width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.requested_height)
        try:
            # Keep only the newest frame in the driver buffer when supported.
            self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except cv2.error:
            log.debug("Backend does not support buffer size control")
        width = int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if (width, height) != (self.requested_width, self.requested_height):
            log.warning(
                "Camera does not support %dx%d; using %dx%d",
                self.requested_width,
                self.requested_height,
                width,
                height,
            )
        log.info(
            "Camera %d opened (%s, %dx%d)",
            self.index,
            self._backend_name,
            width,
            height,
        )

    def release(self) -> None:
        """Release the device. Safe to call multiple times."""
        if self._cap is not None:
            self._cap.release()
            self._cap = None
            log.info("Camera %d released", self.index)

    def __enter__(self) -> Webcam:
        self.open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.release()

    # -- state -----------------------------------------------------------

    @property
    def is_open(self) -> bool:
        return self._cap is not None and self._cap.isOpened()

    @property
    def width(self) -> int:
        return int(self._cap.get(cv2.CAP_PROP_FRAME_WIDTH)) if self._cap is not None else 0

    @property
    def height(self) -> int:
        return int(self._cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) if self._cap is not None else 0

    @property
    def backend_name(self) -> str:
        return self._backend_name

    @property
    def fps(self) -> float:
        """Measured capture FPS (frames successfully read per second)."""
        return self._fps.fps

    # -- data ------------------------------------------------------------

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Read the next frame.

        Returns ``(False, None)`` if no frame is available. After too many
        consecutive failures the stream is released and :attr:`is_open`
        becomes False.
        """
        if self._cap is None:
            log.warning("read() called while the camera is not open")
            return False, None
        ok, frame = self._cap.read()
        if not ok or frame is None:
            self._failed_reads += 1
            if self._failed_reads == 1 or self._failed_reads % 10 == 0:
                log.warning(
                    "Failed to read a frame (%d consecutive failures)",
                    self._failed_reads,
                )
            if self._failed_reads >= MAX_CONSECUTIVE_READ_FAILURES:
                log.error(
                    "Camera stopped delivering frames after %d failures",
                    self._failed_reads,
                )
                self.release()
            return False, None
        self._failed_reads = 0
        self._fps.tick()
        return True, frame
