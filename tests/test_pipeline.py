"""End-to-end pipeline test with synthetic landmarks (no camera, no window).

Covers: landmarks -> features -> classifier -> stabilizer -> controller ->
effects, including hand-loss recovery.
"""

from __future__ import annotations

import pytest
from synthetic_hands import ALL_EXTENDED, ALL_FOLDED, make_hand_state

from handfx.gestures.classifier import (
    FIST,
    OPEN_PALM,
    PINCH,
    UNKNOWN,
    VICTORY,
    GestureClassifier,
)
from handfx.gestures.features import extract_features
from handfx.gestures.stabilizer import GestureStabilizer
from handfx.interaction.gesture_controller import InteractionController
from handfx.rendering.effects import Effects
from handfx.types import HandState, Point3, TrackingFrame


def _stable_gesture(landmarks: list[Point3], frames: int = 5) -> str:
    classifier = GestureClassifier()
    stabilizer = GestureStabilizer(confirmation_frames=3)
    gesture = UNKNOWN
    for _ in range(frames):
        gesture = stabilizer.update(classifier.classify(extract_features(landmarks)))
    return gesture


def _tracking(*hands: HandState) -> TrackingFrame:
    return TrackingFrame(timestamp_ms=0, hands=list(hands))


def test_open_palm_drives_expand() -> None:
    hand = make_hand_state(ALL_EXTENDED)
    gesture = _stable_gesture(hand.landmarks)
    assert gesture == OPEN_PALM
    state = InteractionController().update(_tracking(hand), [gesture])
    assert state.effect_mode == "expand"
    output = Effects().update(state.effect_mode, state.effect_intensity)
    assert output.particle_mode == "expand"


def test_fist_drives_attract() -> None:
    hand = make_hand_state(ALL_FOLDED, thumb_tip=Point3(-0.20, -0.45, 0.0))
    gesture = _stable_gesture(hand.landmarks)
    assert gesture == FIST
    state = InteractionController().update(_tracking(hand), [gesture])
    assert state.effect_mode == "attract"


def test_pinch_focuses_with_rising_intensity() -> None:
    hand = make_hand_state(ALL_EXTENDED, pinch=True)
    gesture = _stable_gesture(hand.landmarks)
    assert gesture == PINCH
    controller = InteractionController()
    state = controller.update(_tracking(hand), [gesture])
    for _ in range(30):
        state = controller.update(_tracking(hand), [gesture])
    assert state.effect_mode == "focus"
    assert state.effect_intensity > 0.9


def test_victory_cycles_preset_once() -> None:
    hand = make_hand_state(
        {"index": True, "middle": True, "ring": False, "pinky": False}
    )
    gesture = _stable_gesture(hand.landmarks)
    assert gesture == VICTORY
    effects = Effects()
    effects.update("idle", 0.0)
    for _ in range(10):
        state = InteractionController().update(_tracking(hand), [gesture])
        output = effects.update(state.effect_mode, state.effect_intensity)
    assert output.preset_index == 1


def test_hand_loss_returns_safe_state() -> None:
    controller = InteractionController()
    for _ in range(50):
        controller.update(
            _tracking(
                make_hand_state(ALL_EXTENDED),
                make_hand_state(ALL_FOLDED, side="left"),
            )
        )
    state = controller.update(_tracking())
    for _ in range(300):
        state = controller.update(_tracking())
    assert state.hand_count == 0
    assert state.target_position is None
    assert state.object_scale == pytest.approx(1.0, abs=0.01)


def test_long_gesture_sequence_stays_valid() -> None:
    controller = InteractionController()
    effects = Effects()
    hand = make_hand_state(ALL_EXTENDED)
    gestures = [OPEN_PALM, FIST, PINCH, VICTORY, UNKNOWN]
    for step in range(300):
        gesture = gestures[(step // 20) % len(gestures)]
        state = controller.update(_tracking(hand), [gesture])
        output = effects.update(state.effect_mode, state.effect_intensity)
        assert 0.0 <= output.intensity <= 1.0
        assert output.particle_mode in ("idle", "expand", "attract", "focus")
        assert controller.scale_min <= state.object_scale <= controller.scale_max
        assert state.target_position is not None
        x, _, z = state.target_position
        assert -controller.x_extent <= x <= controller.x_extent
        assert -controller.z_extent <= z <= controller.z_extent
