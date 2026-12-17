"""Verify the installed dependency set can be imported."""

from __future__ import annotations


def test_core_dependencies_importable() -> None:
    import cv2
    import mediapipe
    import numpy
    import panda3d.core

    assert mediapipe.__version__
    assert cv2.__version__
    assert numpy.__version__
    assert panda3d.core.PandaSystem.getVersionString()
