"""Deterministic gesture rules with pinch hysteresis."""

from __future__ import annotations

from handfx.config import APP_CONFIG
from handfx.gestures.features import HandFeatures

OPEN_PALM = "OPEN_PALM"
FIST = "FIST"
PINCH = "PINCH"
VICTORY = "VICTORY"
POINTING = "POINTING"
UNKNOWN = "UNKNOWN"

KNOWN_GESTURES = (OPEN_PALM, FIST, PINCH, VICTORY, POINTING)


class GestureClassifier:
    """Maps hand features to gesture labels.

    Pinch uses separate enter/exit thresholds (hysteresis) and keeps that
    state on the instance, so use one classifier per hand.
    """

    def __init__(
        self,
        pinch_enter: float | None = None,
        pinch_exit: float | None = None,
    ) -> None:
        config = APP_CONFIG["gesture"]
        self.pinch_enter = (
            config["pinch_enter_threshold"] if pinch_enter is None else pinch_enter
        )
        self.pinch_exit = (
            config["pinch_exit_threshold"] if pinch_exit is None else pinch_exit
        )
        if self.pinch_exit < self.pinch_enter:
            raise ValueError("pinch_exit threshold must be >= pinch_enter threshold")
        self._pinch_active = False

    @property
    def pinch_active(self) -> bool:
        return self._pinch_active

    def reset(self) -> None:
        self._pinch_active = False

    def _update_pinch(self, ratio: float) -> bool:
        threshold = self.pinch_exit if self._pinch_active else self.pinch_enter
        self._pinch_active = ratio < threshold
        return self._pinch_active

    def classify(self, features: HandFeatures) -> str:
        """Return one of the gesture labels; UNKNOWN when no rule matches.

        Precedence: PINCH (specific pose) > VICTORY > POINTING > FIST > OPEN_PALM.
        """
        pinch = self._update_pinch(features.pinch_ratio)
        if pinch and features.index_reaching:
            return PINCH
        if (
            features.index_extended
            and features.middle_extended
            and not features.ring_extended
            and not features.pinky_extended
        ):
            return VICTORY
        if (
            features.index_extended
            and not features.middle_extended
            and not features.ring_extended
            and not features.pinky_extended
        ):
            return POINTING
        if features.four_fingers_folded:
            return FIST
        if features.four_fingers_extended and features.thumb_extended:
            return OPEN_PALM
        return UNKNOWN
