"""Shared data contract between tracking, gestures, interaction and rendering.

These structures are deliberately independent from MediaPipe and Panda3D
types so that each layer can be unit-tested in isolation.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Wrist and the four finger MCPs: a stable approximation of the palm center.
_PALM_LANDMARK_INDICES = (0, 5, 9, 13, 17)


@dataclass(frozen=True)
class Point3:
    """A 3D point: normalized image coordinates or hand-relative world coordinates."""

    x: float
    y: float
    z: float

    def as_tuple(self) -> tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class HandState:
    """One detected hand for one frame.

    ``side`` is the user's anatomical side ("left"/"right"), or "unknown" when
    the classifier provides no usable label. ``landmarks`` holds the 21
    normalized image landmarks; ``world_landmarks`` holds hand-relative
    coordinates when the model provides them.
    """

    side: str
    landmarks: list[Point3]
    detected_at_ms: int
    world_landmarks: list[Point3] | None = None

    @property
    def center(self) -> Point3:
        """Palm center: mean of the wrist and the four finger MCPs."""
        palm = [self.landmarks[i] for i in _PALM_LANDMARK_INDICES]
        count = len(palm)
        return Point3(
            sum(p.x for p in palm) / count,
            sum(p.y for p in palm) / count,
            sum(p.z for p in palm) / count,
        )


@dataclass
class TrackingFrame:
    """All hands detected for one video frame."""

    timestamp_ms: int
    hands: list[HandState] = field(default_factory=list)


@dataclass
class InteractionState:
    """Scene control parameters derived from hand tracking."""

    hand_count: int
    target_position: tuple[float, float, float] | None
    object_scale: float
    effect_mode: str = "none"
    effect_intensity: float = 0.0
