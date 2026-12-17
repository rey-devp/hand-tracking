"""Deterministic tests for the rolling FPS meter."""

from __future__ import annotations

import pytest

from handfx.utils.fps import FpsMeter


def test_empty_meter_reports_zero() -> None:
    assert FpsMeter().fps == 0.0


def test_single_sample_reports_zero() -> None:
    meter = FpsMeter()
    meter.tick(1.0)
    assert meter.fps == 0.0


def test_steady_ticks_give_expected_rate() -> None:
    meter = FpsMeter(window=30)
    for i in range(11):
        meter.tick(i * 0.1)  # one event every 100 ms -> 10 Hz
    assert meter.fps == pytest.approx(10.0)


def test_non_increasing_timestamps_report_zero() -> None:
    meter = FpsMeter()
    meter.tick(5.0)
    meter.tick(5.0)
    assert meter.fps == 0.0


def test_reset_clears_history() -> None:
    meter = FpsMeter()
    meter.tick(0.0)
    meter.tick(1.0)
    meter.reset()
    assert meter.fps == 0.0


def test_window_must_be_usable() -> None:
    with pytest.raises(ValueError):
        FpsMeter(window=1)
