"""Effect presets and gesture-driven mode transitions.

The state machine is kept free of Panda3D so it can be unit-tested; the scene
applies its output to the particle system and object colours.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EffectPreset:
    """A selectable visual theme."""

    name: str
    particle_color: tuple[float, float, float, float]
    object_color: tuple[float, float, float, float]


PRESETS: tuple[EffectPreset, ...] = (
    EffectPreset("cyan", (0.25, 0.9, 1.0, 1.0), (0.1, 0.8, 0.9, 1.0)),
    EffectPreset("magenta", (1.0, 0.35, 0.9, 1.0), (0.9, 0.2, 0.8, 1.0)),
    EffectPreset("lime", (0.6, 1.0, 0.35, 1.0), (0.4, 0.9, 0.2, 1.0)),
    EffectPreset("gold", (1.0, 0.8, 0.25, 1.0), (1.0, 0.7, 0.1, 1.0)),
)


@dataclass(frozen=True)
class EffectOutput:
    """What the scene should show for one interaction state."""

    particle_mode: str
    intensity: float
    preset_index: int


class Effects:
    """Tracks the active preset and maps interaction modes to particle modes.

    A VICTORY hold ("cycle") advances the preset once on the rising edge, so
    holding the gesture does not keep switching.
    """

    def __init__(self, presets: tuple[EffectPreset, ...] = PRESETS) -> None:
        if not presets:
            raise ValueError("at least one preset is required")
        self._presets = presets
        self._preset_index = 0
        self._last_mode = "idle"

    @property
    def preset_index(self) -> int:
        return self._preset_index

    @property
    def preset(self) -> EffectPreset:
        return self._presets[self._preset_index]

    def update(self, mode: str, intensity: float) -> EffectOutput:
        """Advance the transition state for one interaction update."""
        if mode == "cycle" and self._last_mode != "cycle":
            self._preset_index = (self._preset_index + 1) % len(self._presets)
        self._last_mode = mode
        particle_mode = "idle" if mode == "cycle" else mode
        return EffectOutput(
            particle_mode=particle_mode,
            intensity=min(1.0, max(0.0, intensity)),
            preset_index=self._preset_index,
        )
