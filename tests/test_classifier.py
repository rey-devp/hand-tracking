"""Unit tests for the gesture rule set and pinch hysteresis."""

from __future__ import annotations

import pytest

from handfx.gestures.classifier import (
    FIST,
    OPEN_PALM,
    PINCH,
    POINTING,
    UNKNOWN,
    VICTORY,
    GestureClassifier,
)
from handfx.gestures.features import HandFeatures


def _features(**overrides: object) -> HandFeatures:
    values: dict[str, object] = {
        "palm_width": 0.4,
        "pinch_ratio": 1.0,
        "thumb_extended": False,
        "index_extended": False,
        "index_reaching": True,
        "middle_extended": False,
        "ring_extended": False,
        "pinky_extended": False,
    }
    values.update(overrides)
    return HandFeatures(**values)  # type: ignore[arg-type]


def test_open_palm() -> None:
    classifier = GestureClassifier()
    features = _features(
        thumb_extended=True,
        index_extended=True,
        middle_extended=True,
        ring_extended=True,
        pinky_extended=True,
    )
    assert classifier.classify(features) == OPEN_PALM


def test_fist() -> None:
    assert GestureClassifier().classify(_features()) == FIST


def test_victory() -> None:
    features = _features(index_extended=True, middle_extended=True)
    assert GestureClassifier().classify(features) == VICTORY


def test_pointing() -> None:
    features = _features(index_extended=True)
    assert GestureClassifier().classify(features) == POINTING


def test_ambiguous_pose_is_unknown() -> None:
    features = _features(index_extended=True, ring_extended=True)
    assert GestureClassifier().classify(features) == UNKNOWN


def test_pinch_takes_priority_over_open_palm() -> None:
    classifier = GestureClassifier()
    features = _features(
        pinch_ratio=0.2,
        thumb_extended=True,
        index_extended=True,
        middle_extended=True,
        ring_extended=True,
        pinky_extended=True,
    )
    assert classifier.classify(features) == PINCH


def test_pinch_requires_reaching_index() -> None:
    # A fist can bring the thumb tip close to the folded index tip.
    classifier = GestureClassifier()
    features = _features(pinch_ratio=0.2, index_reaching=False)
    assert classifier.classify(features) == FIST


def test_pinch_hysteresis() -> None:
    classifier = GestureClassifier(pinch_enter=0.30, pinch_exit=0.38)
    assert classifier.classify(_features(pinch_ratio=0.25)) == PINCH
    # Between the thresholds: stays active until the exit threshold is crossed.
    assert classifier.classify(_features(pinch_ratio=0.35)) == PINCH
    assert classifier.classify(_features(pinch_ratio=0.40)) != PINCH
    # Must fall below the enter threshold again before re-activating.
    assert classifier.classify(_features(pinch_ratio=0.35)) != PINCH
    assert classifier.classify(_features(pinch_ratio=0.25)) == PINCH


def test_invalid_pinch_thresholds() -> None:
    with pytest.raises(ValueError):
        GestureClassifier(pinch_enter=0.40, pinch_exit=0.30)
