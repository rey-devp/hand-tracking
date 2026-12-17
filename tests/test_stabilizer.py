"""Unit tests for temporal gesture stabilization."""

from __future__ import annotations

import pytest

from handfx.gestures.classifier import FIST, OPEN_PALM, PINCH, UNKNOWN
from handfx.gestures.stabilizer import GestureStabilizer


def test_initial_state_is_unknown() -> None:
    stabilizer = GestureStabilizer(confirmation_frames=3)
    assert stabilizer.stable == UNKNOWN
    assert stabilizer.update(UNKNOWN) == UNKNOWN


def test_requires_consecutive_confirmation() -> None:
    stabilizer = GestureStabilizer(confirmation_frames=3)
    assert stabilizer.update(FIST) == UNKNOWN
    assert stabilizer.update(FIST) == UNKNOWN
    assert stabilizer.update(FIST) == FIST


def test_single_frame_noise_does_not_switch() -> None:
    stabilizer = GestureStabilizer(confirmation_frames=3)
    for _ in range(3):
        stabilizer.update(OPEN_PALM)
    assert stabilizer.stable == OPEN_PALM
    assert stabilizer.update(FIST) == OPEN_PALM
    assert stabilizer.update(OPEN_PALM) == OPEN_PALM
    assert stabilizer.update(OPEN_PALM) == OPEN_PALM
    assert stabilizer.stable == OPEN_PALM


def test_unknown_can_become_stable_after_confirmation() -> None:
    stabilizer = GestureStabilizer(confirmation_frames=3)
    for _ in range(3):
        stabilizer.update(PINCH)
    for _ in range(3):
        stabilizer.update(UNKNOWN)
    assert stabilizer.stable == UNKNOWN


def test_reset_clears_state() -> None:
    stabilizer = GestureStabilizer(confirmation_frames=2)
    stabilizer.update(FIST)
    stabilizer.update(FIST)
    stabilizer.reset()
    assert stabilizer.stable == UNKNOWN
    assert stabilizer.update(FIST) == UNKNOWN


def test_invalid_confirmation_frames() -> None:
    with pytest.raises(ValueError):
        GestureStabilizer(confirmation_frames=0)
