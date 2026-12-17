"""Synthetic hand landmarks shared by the test suite (no camera needed)."""

from __future__ import annotations

import math

from handfx.types import HandState, Point3

_MCP_POSITIONS = {
    5: (-0.20, -0.50),
    9: (-0.07, -0.55),
    13: (0.07, -0.52),
    17: (0.20, -0.45),
}
_CHAINS = {
    5: (6, 7, 8, "index"),
    9: (10, 11, 12, "middle"),
    13: (14, 15, 16, "ring"),
    17: (18, 19, 20, "pinky"),
}


def make_hand_landmarks(
    extended: dict[str, bool],
    thumb_tip: Point3 | None = None,
    pinch: bool = False,
) -> list[Point3]:
    """Build a synthetic 21-landmark hand with per-finger extended/folded pose.

    Coordinates are in a local frame centered near the wrist. ``pinch`` puts
    the thumb tip on the index tip.
    """
    landmarks = [Point3(0.0, 0.0, 0.0)] + [Point3(0.0, 0.0, 0.0) for _ in range(20)]
    for mcp, (pip, dip, tip, name) in _CHAINS.items():
        mx, my = _MCP_POSITIONS[mcp]
        norm = math.hypot(mx, my)
        ux, uy = mx / norm, my / norm
        landmarks[mcp] = Point3(mx, my, 0.0)
        landmarks[pip] = Point3(mx + 0.10 * ux, my + 0.10 * uy, 0.0)
        if extended[name]:
            landmarks[dip] = Point3(mx + 0.18 * ux, my + 0.18 * uy, 0.0)
            landmarks[tip] = Point3(mx + 0.26 * ux, my + 0.26 * uy, 0.0)
        else:
            landmarks[dip] = Point3(mx + 0.04 * ux, my + 0.04 * uy, 0.0)
            landmarks[tip] = Point3(mx - 0.06 * ux, my - 0.06 * uy, 0.0)
    landmarks[2] = Point3(-0.25, -0.10, 0.0)
    landmarks[3] = Point3(-0.35, -0.05, 0.0)
    landmarks[4] = thumb_tip if thumb_tip is not None else Point3(-0.45, 0.0, 0.0)
    if pinch:
        landmarks[4] = landmarks[8]
    return landmarks


def make_hand_state(
    extended: dict[str, bool],
    side: str = "right",
    thumb_tip: Point3 | None = None,
    pinch: bool = False,
) -> HandState:
    """Synthetic HandState shifted into normalized image coordinates."""
    landmarks = make_hand_landmarks(extended, thumb_tip=thumb_tip, pinch=pinch)
    shifted = [Point3(p.x + 0.5, p.y + 0.5, p.z) for p in landmarks]
    return HandState(side=side, landmarks=shifted, detected_at_ms=0)


ALL_EXTENDED = {"index": True, "middle": True, "ring": True, "pinky": True}
ALL_FOLDED = {"index": False, "middle": False, "ring": False, "pinky": False}
