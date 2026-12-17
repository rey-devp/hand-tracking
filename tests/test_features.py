"""Unit tests for landmark-derived hand features."""

from __future__ import annotations

import math

import pytest
from synthetic_hands import ALL_EXTENDED, ALL_FOLDED, make_hand_landmarks

from handfx.gestures.features import (
    extract_features,
    joint_angle_deg,
    palm_width,
    pinch_ratio,
)
from handfx.types import Point3


def test_open_hand_marks_every_finger_extended() -> None:
    features = extract_features(make_hand_landmarks(ALL_EXTENDED))
    assert features.extended_count == 5
    assert features.four_fingers_extended
    assert features.thumb_extended
    assert features.index_reaching


def test_folded_hand_marks_fingers_folded() -> None:
    landmarks = make_hand_landmarks(ALL_FOLDED, thumb_tip=Point3(-0.20, -0.45, 0.0))
    features = extract_features(landmarks)
    assert features.four_fingers_folded
    assert not features.thumb_extended
    assert not features.index_reaching


def test_palm_width_is_rotation_invariant_scale() -> None:
    landmarks = make_hand_landmarks(ALL_EXTENDED)
    assert palm_width(landmarks) == pytest.approx(
        math.dist((-0.20, -0.50), (0.20, -0.45))
    )


def test_pinch_ratio_uses_palm_width() -> None:
    landmarks = make_hand_landmarks(ALL_EXTENDED)
    landmarks[4] = landmarks[8]
    assert pinch_ratio(landmarks) == pytest.approx(0.0)


def test_degenerate_palm_has_no_pinch() -> None:
    landmarks = [Point3(0.5, 0.5, 0.0)] * 21
    assert pinch_ratio(landmarks) == math.inf


def test_joint_angle_of_straight_chain() -> None:
    a, b, c = Point3(0, 0, 0), Point3(1, 0, 0), Point3(2, 0, 0)
    assert joint_angle_deg(a, b, c) == pytest.approx(180.0)


def test_joint_angle_of_right_angle() -> None:
    a, b, c = Point3(0, 0, 0), Point3(1, 0, 0), Point3(1, 1, 0)
    assert joint_angle_deg(a, b, c) == pytest.approx(90.0)


def test_requires_21_landmarks() -> None:
    with pytest.raises(ValueError):
        extract_features([Point3(0, 0, 0)] * 10)
