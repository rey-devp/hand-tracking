"""Unit tests for the exponential moving average."""

from __future__ import annotations

import pytest

from handfx.utils.smoothing import Ema


def test_first_sample_initializes_value() -> None:
    ema = Ema(0.5)
    assert ema.value is None
    assert ema.update(10.0) == 10.0


def test_converges_towards_samples() -> None:
    ema = Ema(0.5, initial=0.0)
    value = 0.0
    for _ in range(20):
        value = ema.update(10.0)
    assert value == pytest.approx(10.0)


def test_alpha_one_passes_through() -> None:
    ema = Ema(1.0)
    assert ema.update(3.0) == 3.0
    assert ema.update(-1.0) == -1.0


def test_reset() -> None:
    ema = Ema(0.5)
    ema.update(5.0)
    ema.reset()
    assert ema.value is None
    ema.reset(2.0)
    assert ema.value == 2.0


def test_invalid_alpha() -> None:
    with pytest.raises(ValueError):
        Ema(0.0)
    with pytest.raises(ValueError):
        Ema(1.5)
