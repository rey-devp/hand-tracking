"""Unit tests for the hand -> scene control mapping."""

from __future__ import annotations

import pytest

from handfx.interaction.gesture_controller import InteractionController
from handfx.types import HandState, InteractionState, Point3, TrackingFrame


def _hand(x: float, y: float, side: str = "right") -> HandState:
    point = Point3(x, y, 0.0)
    return HandState(side=side, landmarks=[point] * 21, detected_at_ms=0)


def _tracking(*hands: HandState) -> TrackingFrame:
    return TrackingFrame(timestamp_ms=0, hands=list(hands))


def _converged(
    controller: InteractionController,
    frame: TrackingFrame,
    steps: int = 200,
) -> InteractionState:
    state = controller.update(frame)
    for _ in range(steps - 1):
        state = controller.update(frame)
    return state


def test_no_hands_yields_no_position() -> None:
    state = InteractionController().update(_tracking())
    assert state.hand_count == 0
    assert state.target_position is None


def test_hand_center_maps_to_scene_plane() -> None:
    controller = InteractionController(mirrored_input=True)
    state = _converged(controller, _tracking(_hand(0.6, 0.25)))
    assert state.target_position == pytest.approx((0.4, 0.0, 0.75), abs=1e-3)


def test_unmirrored_input_flips_x() -> None:
    controller = InteractionController(mirrored_input=False)
    state = _converged(controller, _tracking(_hand(0.6, 0.5)))
    assert state.target_position is not None
    assert state.target_position[0] == pytest.approx(-0.4, abs=1e-3)


def test_position_is_clamped_to_scene_bounds() -> None:
    controller = InteractionController()
    state = _converged(controller, _tracking(_hand(1.0, 0.0)))
    assert state.target_position is not None
    x, _, z = state.target_position
    assert x == pytest.approx(controller.x_extent)
    assert z == pytest.approx(controller.z_extent)


def test_left_hand_is_preferred_as_primary() -> None:
    controller = InteractionController()
    frame = _tracking(_hand(0.25, 0.5, "right"), _hand(0.75, 0.5, "left"))
    state = _converged(controller, frame)
    assert state.target_position is not None
    assert state.target_position[0] == pytest.approx(1.0, abs=1e-3)


def test_two_hand_distance_drives_scale_up() -> None:
    controller = InteractionController()
    close = _converged(controller, _tracking(_hand(0.5, 0.5), _hand(0.55, 0.5)))
    far = _converged(controller, _tracking(_hand(0.1, 0.5), _hand(0.9, 0.5)))
    assert far.object_scale > close.object_scale
    assert far.object_scale <= controller.scale_max


def test_single_hand_eases_scale_back_to_default() -> None:
    controller = InteractionController()
    _converged(controller, _tracking(_hand(0.1, 0.5), _hand(0.9, 0.5)))
    state = _converged(controller, _tracking(_hand(0.5, 0.5)))
    assert state.object_scale == pytest.approx(1.0, abs=0.01)


def test_scale_always_within_limits() -> None:
    controller = InteractionController()
    frames = (
        _tracking(),
        _tracking(_hand(0.0, 0.0), _hand(1.0, 1.0)),
        _tracking(_hand(0.5, 0.5), _hand(0.5, 0.5)),
    )
    for frame in frames:
        state = _converged(controller, frame, steps=50)
        assert controller.scale_min <= state.object_scale <= controller.scale_max


def test_gesture_maps_to_effect_mode() -> None:
    controller = InteractionController()
    hand = _hand(0.5, 0.5)
    assert controller.update(_tracking(hand), ["OPEN_PALM"]).effect_mode == "expand"
    assert controller.update(_tracking(hand), ["FIST"]).effect_mode == "attract"
    assert controller.update(_tracking(hand), ["VICTORY"]).effect_mode == "cycle"
    assert controller.update(_tracking(hand), ["PINCH"]).effect_mode == "focus"
    assert controller.update(_tracking(hand), ["POINTING"]).effect_mode == "idle"
    assert controller.update(_tracking(hand), ["UNKNOWN"]).effect_mode == "idle"


def test_pinch_raises_intensity_smoothly() -> None:
    controller = InteractionController()
    hand = _hand(0.5, 0.5)
    assert controller.update(_tracking(hand), ["FIST"]).effect_intensity == 0.0
    state = controller.update(_tracking(hand), ["PINCH"])
    assert 0.0 < state.effect_intensity < 1.0
    for _ in range(50):
        state = controller.update(_tracking(hand), ["PINCH"])
    assert state.effect_intensity > 0.9


def test_effect_follows_primary_hand() -> None:
    controller = InteractionController()
    frame = _tracking(_hand(0.25, 0.5, "right"), _hand(0.75, 0.5, "left"))
    state = controller.update(frame, ["OPEN_PALM", "FIST"])
    assert state.effect_mode == "attract"  # left hand is primary -> index 1
