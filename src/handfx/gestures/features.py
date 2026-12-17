"""Scale-independent hand features derived from the 21 landmarks.

Distances and angles use the normalized image x/y plane. MediaPipe's z values
are not metrically comparable across landmarks, so they are intentionally
ignored here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from handfx.config import APP_CONFIG
from handfx.types import Point3

_EPS = 1e-6
_WRIST = 0
_THUMB_MCP, _THUMB_IP, _THUMB_TIP = 2, 3, 4
_THUMB_REFERENCE = 5  # index MCP

# mcp, pip, tip for the four non-thumb fingers.
_FINGER_JOINTS: dict[str, tuple[int, int, int]] = {
    "index": (5, 6, 8),
    "middle": (9, 10, 12),
    "ring": (13, 14, 16),
    "pinky": (17, 18, 20),
}


def distance(a: Point3, b: Point3) -> float:
    """Distance in the normalized image plane."""
    return math.hypot(a.x - b.x, a.y - b.y)


def joint_angle_deg(a: Point3, b: Point3, c: Point3) -> float:
    """Angle at joint ``b`` between segments b->a and b->c, in degrees.

    A straight chain (a, b, c collinear with b in the middle) is ~180 degrees.
    """
    v1 = (a.x - b.x, a.y - b.y)
    v2 = (c.x - b.x, c.y - b.y)
    len1 = math.hypot(*v1)
    len2 = math.hypot(*v2)
    if len1 < _EPS or len2 < _EPS:
        return 0.0
    cos = (v1[0] * v2[0] + v1[1] * v2[1]) / (len1 * len2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


@dataclass(frozen=True)
class HandFeatures:
    """Pose features for one hand in one frame."""

    palm_width: float
    pinch_ratio: float
    thumb_extended: bool
    index_extended: bool
    index_reaching: bool
    middle_extended: bool
    ring_extended: bool
    pinky_extended: bool

    @property
    def extended_count(self) -> int:
        return sum(
            (
                self.thumb_extended,
                self.index_extended,
                self.middle_extended,
                self.ring_extended,
                self.pinky_extended,
            )
        )

    @property
    def four_fingers_extended(self) -> bool:
        return (
            self.index_extended
            and self.middle_extended
            and self.ring_extended
            and self.pinky_extended
        )

    @property
    def four_fingers_folded(self) -> bool:
        return not (
            self.index_extended
            or self.middle_extended
            or self.ring_extended
            or self.pinky_extended
        )


def palm_width(landmarks: list[Point3]) -> float:
    """Index-MCP to pinky-MCP distance: a rotation-invariant hand scale."""
    return distance(landmarks[5], landmarks[17])


def pinch_ratio(landmarks: list[Point3]) -> float:
    """Thumb-tip to index-tip distance normalized by palm width.

    Returns ``inf`` when the palm width is degenerate (no usable pinch).
    """
    width = palm_width(landmarks)
    if width < _EPS:
        return math.inf
    return distance(landmarks[4], landmarks[8]) / width


def _finger_extended(
    landmarks: list[Point3],
    wrist: Point3,
    mcp: int,
    pip: int,
    tip: int,
    max_deviation_deg: float,
) -> bool:
    """A finger is extended when its joints are straight and the tip reaches
    farther from the wrist than the PIP joint."""
    straight = (
        joint_angle_deg(landmarks[mcp], landmarks[pip], landmarks[tip])
        >= 180.0 - max_deviation_deg
    )
    reaching = distance(landmarks[tip], wrist) > distance(landmarks[pip], wrist)
    return straight and reaching


def extract_features(landmarks: list[Point3]) -> HandFeatures:
    """Compute normalized pose features for one hand."""
    if len(landmarks) != 21:
        raise ValueError(f"expected 21 landmarks, got {len(landmarks)}")
    gesture_config = APP_CONFIG["gesture"]
    max_deviation = gesture_config["finger_straight_angle_deg"]
    wrist = landmarks[_WRIST]
    width = palm_width(landmarks)
    thumb_extended = (
        joint_angle_deg(
            landmarks[_THUMB_MCP], landmarks[_THUMB_IP], landmarks[_THUMB_TIP]
        )
        >= 180.0 - max_deviation
        and width > _EPS
        and distance(landmarks[_THUMB_TIP], landmarks[_THUMB_REFERENCE]) / width
        >= gesture_config["thumb_extension_ratio"]
    )
    fingers = {
        name: _finger_extended(landmarks, wrist, *joints, max_deviation)
        for name, joints in _FINGER_JOINTS.items()
    }
    return HandFeatures(
        palm_width=width,
        pinch_ratio=pinch_ratio(landmarks),
        thumb_extended=thumb_extended,
        index_extended=fingers["index"],
        # Distinguishes a pinch from a fist, where the thumb tip can also sit
        # close to the folded index tip.
        index_reaching=distance(landmarks[8], wrist) > distance(landmarks[5], wrist),
        middle_extended=fingers["middle"],
        ring_extended=fingers["ring"],
        pinky_extended=fingers["pinky"],
    )
