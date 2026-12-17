"""Panda3D scene: hand-driven object, particles, effects and status HUD."""

from __future__ import annotations

from direct.gui.OnscreenText import OnscreenText
from direct.showbase.ShowBase import ShowBase
from panda3d.core import (
    AmbientLight,
    DirectionalLight,
    TextNode,
    Vec3,
    Vec4,
)

from handfx.config import APP_CONFIG
from handfx.rendering.effects import Effects
from handfx.rendering.particle_system import ParticleSystem
from handfx.types import InteractionState

_CYAN = (0.1, 0.8, 0.9, 1.0)
_WHITE = (1.0, 1.0, 1.0, 1.0)
_GREY = (0.7, 0.7, 0.7, 1.0)
_GOLD = (1.0, 0.85, 0.2, 1.0)


class HandFXScene(ShowBase):
    """Single-window Panda3D scene driven by :class:`InteractionState`."""

    def __init__(self) -> None:
        super().__init__()
        self.disableMouse()
        self.setBackgroundColor(Vec4(0.02, 0.03, 0.06, 1.0))
        self.cam.setPos(0, -9, 1.2)
        self.cam.lookAt(0, 0, 0)
        self._target: Vec3 | None = None
        self._fps_timer = 0.0
        self._particle_mode = "idle"
        self._intensity = 0.0
        self._effects = Effects()
        self._build_lights()
        self._build_object()
        self._build_marker()
        self._build_particles()
        self._build_hud()
        self.taskMgr.add(self._update_task, "handfx-scene-update")
        self.accept("q", self.userExit)
        self.accept("escape", self.userExit)

    # -- construction ----------------------------------------------------

    def _build_lights(self) -> None:
        ambient = AmbientLight("ambient")
        ambient.setColor(Vec4(0.35, 0.4, 0.5, 1.0))
        self.render.setLight(self.render.attachNewNode(ambient))
        key = DirectionalLight("key")
        key.setColor(Vec4(0.9, 0.95, 1.0, 1.0))
        key_node = self.render.attachNewNode(key)
        key_node.setHpr(45, -45, 0)
        self.render.setLight(key_node)

    def _build_object(self) -> None:
        self.object = self.loader.loadModel("models/box")
        self.object.reparentTo(self.render)
        self.object.setColor(*_CYAN)
        outline = self.loader.loadModel("models/box")
        outline.reparentTo(self.object)
        outline.setScale(1.04)
        outline.setColor(*_WHITE)
        outline.setRenderModeWireframe()
        outline.setLightOff()

    def _build_marker(self) -> None:
        self.marker = self.loader.loadModel("models/box")
        self.marker.reparentTo(self.render)
        self.marker.setScale(0.12)
        self.marker.setColor(*_GOLD)
        self.marker.setLightOff()
        self.marker.hide()

    def _build_particles(self) -> None:
        rendering = APP_CONFIG["rendering"]
        self._particles = ParticleSystem(
            self.render,
            count=rendering["particle_count"],
            bounds=rendering["particle_bounds"],
        )

    def _build_hud(self) -> None:
        common = {"scale": 0.05, "mayChange": True, "align": TextNode.ALeft}
        self._hud_title = OnscreenText(
            text="HandFX 3D - hand-controlled scene",
            pos=(-1.3, 0.92),
            fg=_CYAN,
            **common,
        )
        self._hud_hands = OnscreenText(
            text="Hands: 0", pos=(-1.3, 0.84), fg=_WHITE, **common
        )
        self._hud_scale = OnscreenText(
            text="Object scale: 1.00", pos=(-1.3, 0.78), fg=_WHITE, **common
        )
        self._hud_effect = OnscreenText(
            text="Effect: idle", pos=(-1.3, 0.72), fg=_WHITE, **common
        )
        self._hud_fps = OnscreenText(
            text="FPS: 0", pos=(-1.3, 0.66), fg=_GREY, **common
        )
        OnscreenText(
            text="Q / ESC: quit",
            pos=(-1.3, -0.92),
            fg=_GREY,
            scale=0.05,
            align=TextNode.ALeft,
        )

    # -- runtime -----------------------------------------------------------

    def apply(self, state: InteractionState) -> None:
        """Apply smoothed control values to the scene, effects and HUD."""
        self._hud_hands.setText(f"Hands: {state.hand_count}")
        self._hud_scale.setText(f"Object scale: {state.object_scale:.2f}")
        self.object.setScale(state.object_scale)
        if state.target_position is None:
            self._target = None
            self.marker.hide()
        else:
            self._target = Vec3(*state.target_position)
            self.marker.show()
            self.marker.setPos(self._target)

        output = self._effects.update(state.effect_mode, state.effect_intensity)
        self._particle_mode = output.particle_mode
        self._intensity = output.intensity
        preset = self._effects.preset
        self._particles.set_tint(preset.particle_color)
        self.object.setColor(*preset.object_color)
        self._hud_effect.setText(
            f"Effect: {state.effect_mode} | preset: {preset.name}"
            f" | intensity: {output.intensity:.2f}"
        )

    def _update_task(self, task):
        dt = self.clock.getDt()
        self.object.setH(self.object.getH() + 25.0 * dt)
        goal = self._target if self._target is not None else Vec3(0, 0, 0)
        current = self.object.getPos()
        self.object.setPos(current + (goal - current) * min(1.0, 10.0 * dt))
        self._particles.update(dt, goal, self._particle_mode, self._intensity)
        self._fps_timer += dt
        if self._fps_timer >= 0.25:
            self._fps_timer = 0.0
            self._hud_fps.setText(f"FPS: {self.clock.getAverageFrameRate():.0f}")
        return task.cont

    def destroy(self) -> None:
        self._particles.destroy()
        super().destroy()
