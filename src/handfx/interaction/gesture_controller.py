"""Map hand tracking into smoothed, clamped scene control parameters."""

from __future__ import annotations

import logging
import math

from handfx.config import APP_CONFIG
from handfx.gestures.classifier import (
    FIST,
    OPEN_PALM,
    PINCH,
    POINTING,
    UNKNOWN,
    VICTORY,
)
from handfx.types import HandState, InteractionState, TrackingFrame
from handfx.utils.smoothing import Ema

log = logging.getLogger(__name__)

_EFFECT_MODES = {
    OPEN_PALM: "expand",
    FIST: "attract",
    PINCH: "focus",
    VICTORY: "cycle",
    POINTING: "idle",
    UNKNOWN: "idle",
}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _smoothstep(edge0: float, edge1: float, value: float) -> float:
    if edge1 <= edge0:
        return 1.0 if value >= edge1 else 0.0
    t = _clamp((value - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class InteractionController:
    """Turns tracking + gestures into an :class:`InteractionState`.

    Missing-hand behavior (documented per control, see PRD section 8.3):

    - position: follows the primary hand (left preferred, else right). With no
      hands, ``target_position`` is None and the scene eases back to center.
    - scale: follows the normalized distance between both hands. With fewer
      than two hands it eases back to the default scale 1.0.
    - effects: driven by the primary hand's stabilized gesture; pinch raises
      ``effect_intensity`` smoothly and releases it when the pinch ends.

    Input is expected in the canonical selfie view when ``mirrored_input`` is
    True (same convention as :class:`HandTracker`).
    """

    def __init__(self, mirrored_input: bool = True) -> None:
        interaction = APP_CONFIG["interaction"]
        rendering = APP_CONFIG["rendering"]
        camera = APP_CONFIG["camera"]
        self.mirrored_input = mirrored_input
        self.x_extent = interaction["scene_x_extent"]
        self.z_extent = interaction["scene_z_extent"]
        self.scale_min = rendering["min_object_scale"]
        self.scale_max = rendering["max_object_scale"]
        self._distance_min = interaction["two_hand_distance_min"]
        self._distance_max = interaction["two_hand_distance_max"]
        self._aspect = camera["width"] / camera["height"]
        self._x = Ema(interaction["position_alpha"])
        self._z = Ema(interaction["position_alpha"])
        self._scale = Ema(interaction["scale_alpha"], initial=1.0)
        self._intensity = Ema(interaction["intensity_alpha"], initial=0.0)

    def reset(self) -> None:
        """Forget smoothing history (e.g. when the camera stream restarts)."""
        self._x.reset()
        self._z.reset()
        self._scale.reset(1.0)
        self._intensity.reset(0.0)

    def update(
        self,
        tracking: TrackingFrame,
        gestures: list[str] | None = None,
    ) -> InteractionState:
        """Compute the control state for one tracking frame.

        ``gestures`` is aligned with ``tracking.hands`` when provided.
        """
        hands = tracking.hands
        primary = self._primary_hand_index(hands)
        gesture = (
            gestures[primary]
            if gestures and primary is not None and primary < len(gestures)
            else UNKNOWN
        )
        return InteractionState(
            hand_count=len(hands),
            target_position=self._target_position(hands, primary),
            object_scale=self._object_scale(hands),
            effect_mode=_EFFECT_MODES.get(gesture, "idle"),
            effect_intensity=self._intensity.update(1.0 if gesture == PINCH else 0.0),
        )

    # -- position --------------------------------------------------------

    @staticmethod
    def _primary_hand_index(hands: list[HandState]) -> int | None:
        for index, hand in enumerate(hands):
            if hand.side == "left":
                return index
        return 0 if hands else None

    def _target_position(
        self,
        hands: list[HandState],
        primary: int | None,
    ) -> tuple[float, float, float] | None:
        if primary is None:
            return None
        center = hands[primary].center
        x = center.x if self.mirrored_input else 1.0 - center.x
        scene_x = (x - 0.5) * 2.0 * self.x_extent
        scene_z = (0.5 - center.y) * 2.0 * self.z_extent
        return (
            _clamp(self._x.update(scene_x), -self.x_extent, self.x_extent),
            0.0,
            _clamp(self._z.update(scene_z), -self.z_extent, self.z_extent),
        )

    # -- scale -----------------------------------------------------------

    def _two_hand_distance(self, hands: list[HandState]) -> float | None:
        if len(hands) < 2:
            return None
        first, second = hands[0].center, hands[1].center
        dx = first.x - second.x
        dy = (first.y - second.y) / self._aspect
        return math.hypot(dx, dy)

    def _object_scale(self, hands: list[HandState]) -> float:
        distance = self._two_hand_distance(hands)
        if distance is None:
            target = 1.0
        else:
            t = _smoothstep(self._distance_min, self._distance_max, distance)
            target = self.scale_min + t * (self.scale_max - self.scale_min)
        return _clamp(self._scale.update(target), self.scale_min, self.scale_max)
