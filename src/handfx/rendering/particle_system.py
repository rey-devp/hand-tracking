"""Reusable batched particle system.

``ParticleField`` is the pure NumPy simulation (no Panda3D dependency, so it
is unit-testable); ``ParticleSystem`` renders it as a single GeomPoints node
whose vertex buffer is updated in place every frame - particles are never
recreated.
"""

from __future__ import annotations

import math

import numpy as np
from panda3d.core import (
    Geom,
    GeomNode,
    GeomPoints,
    GeomVertexData,
    GeomVertexFormat,
    GeomVertexWriter,
    NodePath,
    OmniBoundingVolume,
    TransparencyAttrib,
)

DEFAULT_MODES = ("idle", "expand", "attract", "focus")


class ParticleField:
    """Particle positions and velocities updated with simple forces."""

    MODES = DEFAULT_MODES

    def __init__(self, count: int = 200, bounds: float = 3.0, seed: int = 7) -> None:
        if count < 1:
            raise ValueError("count must be >= 1")
        if bounds <= 0:
            raise ValueError("bounds must be > 0")
        self.count = count
        self.bounds = bounds
        rng = np.random.default_rng(seed)
        self.positions = rng.uniform(-bounds * 0.5, bounds * 0.5, (count, 3))
        self.velocities = np.zeros((count, 3), dtype=np.float64)

    def update(
        self,
        dt: float,
        target: tuple[float, float, float] = (0.0, 0.0, 0.0),
        mode: str = "idle",
        intensity: float = 0.5,
    ) -> np.ndarray:
        """Advance the simulation and return the positions array."""
        if mode not in self.MODES:
            raise ValueError(f"unknown particle mode: {mode}")
        if dt <= 0.0:
            return self.positions
        intensity = min(1.0, max(0.0, float(intensity)))
        center = np.asarray(target, dtype=np.float64)
        offset = self.positions - center
        distance = np.linalg.norm(offset, axis=1, keepdims=True) + 1e-6
        direction = offset / distance

        if mode == "expand":
            accel = direction * (2.0 + 5.0 * intensity)
        elif mode == "attract":
            accel = -direction * (2.0 + 5.0 * intensity)
        elif mode == "focus":
            accel = -direction * (4.0 + 8.0 * intensity)
        else:  # idle: slow orbit around the target in the xz plane
            tangent = np.stack(
                (-direction[:, 2], np.zeros(self.count), direction[:, 0]), axis=1
            )
            accel = tangent * 0.8

        self.velocities += accel * dt
        self.velocities *= math.exp(-1.5 * dt)
        max_speed = 6.0
        np.clip(self.velocities, -max_speed, max_speed, out=self.velocities)
        self.positions += self.velocities * dt
        np.clip(self.positions, -self.bounds, self.bounds, out=self.positions)
        return self.positions


class ParticleSystem:
    """Batched point rendering of a :class:`ParticleField`."""

    def __init__(
        self,
        parent: NodePath,
        count: int = 200,
        bounds: float = 3.0,
        seed: int = 7,
    ) -> None:
        self.field = ParticleField(count=count, bounds=bounds, seed=seed)
        self._node = self._build_geometry(parent)

    def _build_geometry(self, parent: NodePath) -> NodePath:
        count = self.field.count
        vertex_data = GeomVertexData(
            "handfx-particles", GeomVertexFormat.getV3c4(), Geom.UHDynamic
        )
        vertex_data.setNumRows(count)
        vertex = GeomVertexWriter(vertex_data, "vertex")
        color = GeomVertexWriter(vertex_data, "color")
        rng = np.random.default_rng(11)
        for index in range(count):
            vertex.addData3(*self.field.positions[index])
            # White-ish base colour; themes tint it through setColorScale.
            color.addData4(1.0, 1.0, 1.0, float(rng.uniform(0.35, 0.9)))

        primitive = GeomPoints(Geom.UHDynamic)
        primitive.addNextVertices(count)
        primitive.closePrimitive()

        geom = Geom(vertex_data)
        geom.addPrimitive(primitive)
        # Positions change every frame; skip stale-bounds culling.
        geom.setBounds(OmniBoundingVolume())

        node = GeomNode("handfx-particles")
        node.addGeom(geom)
        path = parent.attachNewNode(node)
        path.setLightOff()
        path.setTransparency(TransparencyAttrib.MAlpha)
        path.setRenderModeThickness(3)
        path.setDepthWrite(False)
        return path

    def update(
        self,
        dt: float,
        target: tuple[float, float, float],
        mode: str,
        intensity: float,
    ) -> None:
        """Advance the simulation and rewrite the existing vertex buffer."""
        positions = self.field.update(dt, target, mode, intensity)
        vertex_data = self._node.node().modifyGeom(0).modifyVertexData()
        vertex = GeomVertexWriter(vertex_data, "vertex")
        for index in range(self.field.count):
            vertex.addData3(*positions[index])

    def set_tint(self, color: tuple[float, float, float, float]) -> None:
        """Tint all particles (multiplied with their per-vertex colours)."""
        self._node.setColorScale(*color)

    def destroy(self) -> None:
        self._node.removeNode()
