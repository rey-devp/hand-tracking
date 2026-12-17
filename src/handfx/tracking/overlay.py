"""Landmark and skeleton drawing for the tracking demo."""

from __future__ import annotations

import cv2
import numpy as np

from handfx.types import HandState, TrackingFrame

# MediaPipe 21-landmark topology.
HAND_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),          # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # index
    (5, 9), (9, 10), (10, 11), (11, 12),      # middle
    (9, 13), (13, 14), (14, 15), (15, 16),    # ring
    (13, 17), (17, 18), (18, 19), (19, 20),   # pinky
    (0, 17),                                 # palm
)

_SIDE_COLORS = {
    "left": (0, 165, 255),    # orange (BGR)
    "right": (255, 200, 0),   # cyan
    "unknown": (200, 200, 200),
}


def draw_hand(frame: np.ndarray, hand: HandState) -> None:
    """Draw one hand's skeleton, landmark points and side label."""
    height, width = frame.shape[:2]
    points = [(int(p.x * width), int(p.y * height)) for p in hand.landmarks]
    color = _SIDE_COLORS.get(hand.side, _SIDE_COLORS["unknown"])
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, points[a], points[b], color, 2, cv2.LINE_AA)
    for x, y in points:
        cv2.circle(frame, (x, y), 3, (255, 255, 255), -1, cv2.LINE_AA)
    label = hand.side.capitalize()
    origin = (max(points[0][0] - 10, 0), points[0][1] + 26)
    cv2.putText(frame, label, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(frame, label, origin, cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 1, cv2.LINE_AA)


def draw_tracking_overlay(frame: np.ndarray, tracking: TrackingFrame) -> None:
    """Draw every hand in a tracking frame."""
    for hand in tracking.hands:
        draw_hand(frame, hand)
