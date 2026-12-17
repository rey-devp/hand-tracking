"""Unit tests for the MediaPipe result -> TrackingFrame mapping."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from handfx.tracking.landmark_mapper import to_tracking_frame


def _lm(x: float = 0.0, y: float = 0.0, z: float = 0.0) -> SimpleNamespace:
    return SimpleNamespace(x=x, y=y, z=z)


def _category(name: str) -> SimpleNamespace:
    return SimpleNamespace(category_name=name, score=0.9)


def _result(
    hands: list[list[Any]] | None = None,
    handedness: list[list[Any]] | None = None,
    world: list[list[Any]] | None = None,
) -> SimpleNamespace:
    return SimpleNamespace(
        hand_landmarks=hands or [],
        handedness=handedness or [],
        hand_world_landmarks=world or [],
    )


def _landmarks() -> list[SimpleNamespace]:
    return [_lm(i / 20, i / 20, 0.0) for i in range(21)]


def test_maps_all_landmarks_and_metadata() -> None:
    frame = to_tracking_frame(_result([_landmarks()], [[_category("Right")]]), timestamp_ms=123)
    assert frame.timestamp_ms == 123
    assert len(frame.hands) == 1
    hand = frame.hands[0]
    assert hand.side == "right"
    assert len(hand.landmarks) == 21
    assert hand.detected_at_ms == 123
    assert hand.world_landmarks is None


def test_keeps_side_for_mirrored_input() -> None:
    frame = to_tracking_frame(
        _result([_landmarks()], [[_category("Left")]]), 1, mirrored_input=True
    )
    assert frame.hands[0].side == "left"


def test_swaps_side_for_unmirrored_input() -> None:
    frame = to_tracking_frame(
        _result([_landmarks()], [[_category("Left")]]), 1, mirrored_input=False
    )
    assert frame.hands[0].side == "right"


def test_unknown_side_without_handedness() -> None:
    frame = to_tracking_frame(_result([_landmarks()], []), 1)
    assert frame.hands[0].side == "unknown"


def test_incomplete_landmark_set_is_ignored() -> None:
    frame = to_tracking_frame(_result([[_lm()] * 10], [[_category("Left")]]), 1)
    assert frame.hands == []


def test_maps_world_landmarks() -> None:
    frame = to_tracking_frame(
        _result([_landmarks()], [[_category("Left")]], [[_lm(0.1, 0.2, 0.3)] * 21]),
        1,
    )
    assert frame.hands[0].world_landmarks is not None
    assert frame.hands[0].world_landmarks[0].z == 0.3


def test_empty_result() -> None:
    frame = to_tracking_frame(_result(), 5)
    assert frame.timestamp_ms == 5
    assert frame.hands == []
