"""Smoothing helpers for continuous control values."""

from __future__ import annotations


class Ema:
    """Exponential moving average.

    ``alpha = 1`` means no smoothing; smaller values are smoother but laggier.
    The first sample initializes the value.
    """

    def __init__(self, alpha: float, initial: float | None = None) -> None:
        if not 0.0 < alpha <= 1.0:
            raise ValueError("alpha must be in (0, 1]")
        self.alpha = alpha
        self._value = initial

    @property
    def value(self) -> float | None:
        return self._value

    def update(self, sample: float) -> float:
        if self._value is None:
            self._value = sample
        else:
            self._value += self.alpha * (sample - self._value)
        return self._value

    def reset(self, value: float | None = None) -> None:
        self._value = value
