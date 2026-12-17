"""MediaPipe Hand Landmarker integration in VIDEO mode."""

from __future__ import annotations

import logging
from pathlib import Path
from types import TracebackType

import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions, vision

from handfx.config import APP_CONFIG, get_model_path
from handfx.tracking.landmark_mapper import to_tracking_frame
from handfx.types import TrackingFrame

log = logging.getLogger(__name__)


class HandTracker:
    """Runs MediaPipe hand detection on webcam frames.

    Frames are BGR uint8 arrays as produced by OpenCV. By default the input is
    assumed to be in the canonical selfie view (horizontally mirrored), so
    MediaPipe handedness labels match the user's anatomical sides; pass
    ``mirrored_input=False`` when feeding unmirrored frames.
    """

    def __init__(
        self,
        model_path: str | Path | None = None,
        max_hands: int | None = None,
        mirrored_input: bool = True,
    ) -> None:
        tracking = APP_CONFIG["tracking"]
        self._model_path = get_model_path() if model_path is None else Path(model_path)
        if not self._model_path.is_file():
            raise FileNotFoundError(
                f"Hand landmarker model not found at {self._model_path} - "
                "see README for the download step"
            )
        self.mirrored_input = mirrored_input
        options = vision.HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(self._model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_hands=tracking["max_hands"] if max_hands is None else max_hands,
            min_hand_detection_confidence=tracking["detection_confidence"],
            min_hand_presence_confidence=tracking["presence_confidence"],
            min_tracking_confidence=tracking["tracking_confidence"],
        )
        self._landmarker: vision.HandLandmarker | None = vision.HandLandmarker.create_from_options(options)
        self._last_timestamp_ms = -1
        log.info("Hand tracker ready (model: %s)", self._model_path.name)

    def process(self, frame_bgr: np.ndarray, timestamp_ms: int) -> TrackingFrame:
        """Detect hands in one BGR frame.

        Timestamps are forced to be strictly increasing for MediaPipe VIDEO
        mode, even if the caller's clock repeats or steps backwards.
        """
        if self._landmarker is None:
            raise RuntimeError("HandTracker is closed")
        if frame_bgr.ndim != 3 or frame_bgr.shape[2] != 3:
            raise ValueError("expected a BGR color frame with shape (H, W, 3)")
        if timestamp_ms <= self._last_timestamp_ms:
            timestamp_ms = self._last_timestamp_ms + 1
        self._last_timestamp_ms = timestamp_ms
        rgb = np.ascontiguousarray(frame_bgr[:, :, ::-1])
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        return to_tracking_frame(result, timestamp_ms, mirrored_input=self.mirrored_input)

    def close(self) -> None:
        """Release the MediaPipe landmarker. Safe to call multiple times."""
        if self._landmarker is not None:
            self._landmarker.close()
            self._landmarker = None
            log.info("Hand tracker closed")

    def __enter__(self) -> HandTracker:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
