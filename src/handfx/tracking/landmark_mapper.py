"""Convert MediaPipe hand landmarker output into the application data contract."""

from __future__ import annotations

import logging
from typing import Any

from handfx.types import HandState, Point3, TrackingFrame

log = logging.getLogger(__name__)

EXPECTED_LANDMARKS = 21
_SIDE_SWAP = {"left": "right", "right": "left"}


def _to_points(landmarks: list[Any]) -> list[Point3]:
    return [
        Point3(float(lm.x), float(lm.y), float(getattr(lm, "z", 0.0)))
        for lm in landmarks
    ]


def _hand_side(categories: list[Any], mirrored_input: bool) -> str:
    """Resolve the user's anatomical side from MediaPipe handedness categories.

    MediaPipe labels handedness assuming a mirrored (selfie) input image, so
    labels are swapped when the frame fed to the model was not mirrored.
    """
    if not categories:
        return "unknown"
    name = str(getattr(categories[0], "category_name", "") or "").strip().lower()
    if name not in ("left", "right"):
        return "unknown"
    return name if mirrored_input else _SIDE_SWAP[name]


def to_tracking_frame(
    result: Any,
    timestamp_ms: int,
    mirrored_input: bool = True,
) -> TrackingFrame:
    """Map a ``HandLandmarkerResult`` to a :class:`TrackingFrame`.

    ``mirrored_input`` must describe the image that was actually fed to
    MediaPipe: True for a selfie-view (horizontally flipped) frame. Handedness
    is normalized so ``HandState.side`` is always the user's anatomical side.
    """
    image_hands = result.hand_landmarks or []
    handedness = result.handedness or []
    world_hands = getattr(result, "hand_world_landmarks", None) or []
    hands: list[HandState] = []
    for index, landmarks in enumerate(image_hands):
        if len(landmarks) != EXPECTED_LANDMARKS:
            log.warning(
                "Ignoring hand with %d landmarks (expected %d)",
                len(landmarks),
                EXPECTED_LANDMARKS,
            )
            continue
        side = _hand_side(
            handedness[index] if index < len(handedness) else [],
            mirrored_input,
        )
        world = None
        if index < len(world_hands) and world_hands[index]:
            world = _to_points(world_hands[index])
        hands.append(
            HandState(
                side=side,
                landmarks=_to_points(landmarks),
                world_landmarks=world,
                detected_at_ms=timestamp_ms,
            )
        )
    return TrackingFrame(timestamp_ms=timestamp_ms, hands=hands)
