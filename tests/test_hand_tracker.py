"""Integration tests for the MediaPipe hand tracker."""

from __future__ import annotations

import numpy as np
import pytest

from handfx.config import get_model_path

requires_model = pytest.mark.skipif(
    not get_model_path().is_file(),
    reason="hand landmarker model not available",
)


@requires_model
def test_video_mode_accepts_repeated_timestamps() -> None:
    from handfx.tracking.hand_tracker import HandTracker

    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    with HandTracker(max_hands=2) as tracker:
        first = tracker.process(frame, 1000)
        second = tracker.process(frame, 1000)  # same timestamp must not raise
    assert first.timestamp_ms == 1000
    assert second.timestamp_ms == 1001
    assert first.hands == []
    assert second.hands == []


@requires_model
def test_rejects_frame_without_color_channels() -> None:
    from handfx.tracking.hand_tracker import HandTracker

    with HandTracker(max_hands=2) as tracker:
        with pytest.raises(ValueError):
            tracker.process(np.zeros((480, 640), dtype=np.uint8), 0)


def test_missing_model_raises_clear_error(tmp_path) -> None:
    from handfx.tracking.hand_tracker import HandTracker

    with pytest.raises(FileNotFoundError, match="model not found"):
        HandTracker(model_path=tmp_path / "missing.task")
