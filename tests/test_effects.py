"""Unit tests for effect presets and mode transitions."""

from __future__ import annotations

import pytest

from handfx.rendering.effects import PRESETS, EffectPreset, Effects


def test_starts_on_first_preset() -> None:
    effects = Effects()
    output = effects.update("idle", 0.0)
    assert output.preset_index == 0
    assert effects.preset is PRESETS[0]


def test_victory_rising_edge_cycles_preset_once() -> None:
    effects = Effects()
    effects.update("idle", 0.0)
    assert effects.update("cycle", 0.0).preset_index == 1
    # Holding the gesture must not keep switching.
    assert effects.update("cycle", 0.0).preset_index == 1
    assert effects.update("cycle", 0.0).preset_index == 1
    effects.update("idle", 0.0)
    assert effects.update("cycle", 0.0).preset_index == 2


def test_preset_wraps_around() -> None:
    effects = Effects(presets=(PRESETS[0], PRESETS[1]))
    effects.update("idle", 0.0)
    effects.update("cycle", 0.0)
    effects.update("idle", 0.0)
    effects.update("cycle", 0.0)
    assert effects.preset_index == 0


def test_cycle_mode_renders_idle_particles() -> None:
    effects = Effects()
    assert effects.update("cycle", 0.5).particle_mode == "idle"


def test_intensity_is_clamped() -> None:
    effects = Effects()
    assert effects.update("expand", 5.0).intensity == 1.0
    assert effects.update("expand", -2.0).intensity == 0.0


def test_requires_at_least_one_preset() -> None:
    with pytest.raises(ValueError):
        Effects(presets=())


def test_custom_preset() -> None:
    custom = EffectPreset("custom", (1.0, 0.0, 0.0, 1.0), (0.5, 0.0, 0.0, 1.0))
    effects = Effects(presets=(custom,))
    assert effects.preset.name == "custom"
