"""Rolling FPS measurement."""

from __future__ import annotations

import time
from collections import deque


class FpsMeter:
    """Estimates frames per second from the timestamps of recent events.

    The window is a fixed number of samples. ``tick()`` accepts an explicit
    timestamp so behavior can be tested deterministically.
    """

    def __init__(self, window: int = 30) -> None:
        if window < 2:
            raise ValueError("window must be at least 2")
        self._timestamps: deque[float] = deque(maxlen=window)

    def tick(self, now: float | None = None) -> None:
        """Record one event at ``now`` (perf counter by default)."""
        self._timestamps.append(time.perf_counter() if now is None else now)

    @property
    def fps(self) -> float:
        """Events per second over the current window; 0.0 until measurable."""
        if len(self._timestamps) < 2:
            return 0.0
        elapsed = self._timestamps[-1] - self._timestamps[0]
        if elapsed <= 0:
            return 0.0
        return (len(self._timestamps) - 1) / elapsed

    def reset(self) -> None:
        self._timestamps.clear()
