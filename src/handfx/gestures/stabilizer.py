"""Temporal stabilization for discrete gesture labels."""

from __future__ import annotations

from collections import deque

from handfx.gestures.classifier import UNKNOWN


class GestureStabilizer:
    """Only switches the stable gesture after N consecutive identical frames.

    A short burst of noise (one or two odd frames) cannot change the reported
    gesture. Use one instance per hand.
    """

    def __init__(self, confirmation_frames: int = 3) -> None:
        if confirmation_frames < 1:
            raise ValueError("confirmation_frames must be >= 1")
        self._window: deque[str] = deque(maxlen=confirmation_frames)
        self._stable = UNKNOWN

    @property
    def stable(self) -> str:
        return self._stable

    def update(self, candidate: str) -> str:
        """Feed one frame's candidate label; returns the stable label."""
        self._window.append(candidate)
        if len(self._window) == self._window.maxlen and len(set(self._window)) == 1:
            self._stable = candidate
        return self._stable

    def reset(self) -> None:
        self._window.clear()
        self._stable = UNKNOWN
