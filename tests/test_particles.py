"""Unit tests for the NumPy particle simulation."""

from __future__ import annotations

import numpy as np
import pytest

from handfx.rendering.particle_system import ParticleField


def test_deterministic_with_seed() -> None:
    first = ParticleField(50, seed=1)
    second = ParticleField(50, seed=1)
    assert np.allclose(first.positions, second.positions)


def test_positions_stay_bounded_when_expanding() -> None:
    field = ParticleField(100, bounds=2.0, seed=3)
    for _ in range(200):
        field.update(0.05, target=(0, 0, 0), mode="expand", intensity=1.0)
    assert np.all(np.abs(field.positions) <= 2.0 + 1e-9)


def test_attract_reduces_spread() -> None:
    field = ParticleField(200, bounds=3.0, seed=5)
    before = float(np.mean(np.linalg.norm(field.positions, axis=1)))
    for _ in range(200):
        field.update(0.05, target=(0, 0, 0), mode="attract", intensity=1.0)
    after = float(np.mean(np.linalg.norm(field.positions, axis=1)))
    assert after < before


def test_expand_increases_spread() -> None:
    field = ParticleField(200, bounds=3.0, seed=5)
    before = float(np.mean(np.linalg.norm(field.positions, axis=1)))
    for _ in range(200):
        field.update(0.05, target=(0, 0, 0), mode="expand", intensity=1.0)
    after = float(np.mean(np.linalg.norm(field.positions, axis=1)))
    assert after > before


def test_intensity_is_clamped() -> None:
    field = ParticleField(20)
    field.update(0.1, mode="attract", intensity=99.0)
    field.update(0.1, mode="attract", intensity=-99.0)
    assert np.all(np.isfinite(field.positions))


def test_unknown_mode_raises() -> None:
    with pytest.raises(ValueError):
        ParticleField(10).update(0.1, mode="warp")


def test_invalid_parameters() -> None:
    with pytest.raises(ValueError):
        ParticleField(0)
    with pytest.raises(ValueError):
        ParticleField(10, bounds=0.0)
