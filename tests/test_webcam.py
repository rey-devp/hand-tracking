"""Lifecycle tests for the webcam wrapper (no working camera required)."""

from __future__ import annotations

import pytest

from handfx.camera.webcam import CameraError, Webcam


def test_read_before_open_returns_failure() -> None:
    webcam = Webcam(index=0)
    ok, frame = webcam.read()
    assert ok is False
    assert frame is None


def test_release_is_idempotent() -> None:
    webcam = Webcam(index=0)
    webcam.release()
    webcam.release()
    assert not webcam.is_open


def test_unavailable_camera_raises_camera_error() -> None:
    webcam = Webcam(index=99, backend="any")
    with pytest.raises(CameraError):
        webcam.open()
    assert not webcam.is_open
