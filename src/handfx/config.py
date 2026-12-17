"""Central configuration and defaults.

Runtime values live here so that camera, tracking, gesture and rendering
modules never hard-code their own defaults. Values marked as experimental
must be calibrated against real camera samples before they are trusted.
"""

from __future__ import annotations

from pathlib import Path

# src/handfx/config.py -> repository root
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ASSETS_DIR = PROJECT_ROOT / "assets"

APP_CONFIG = {
    "camera": {
        "index": 0,
        "width": 640,
        "height": 480,
        "mirror_preview": True,
        # "auto" (DirectShow then default), "dshow", "msmf" or "any".
        "backend": "auto",
    },
    "tracking": {
        "model_path": "assets/models/hand_landmarker.task",
        "max_hands": 2,
        "detection_confidence": 0.5,
        "presence_confidence": 0.5,
        "tracking_confidence": 0.5,
    },
    "gesture": {
        # Experimental defaults - calibrate with real camera samples.
        "pinch_enter_threshold": 0.30,
        "pinch_exit_threshold": 0.38,
        "confirmation_frames": 3,
        # Joints count as straight within this deviation from 180 degrees.
        "finger_straight_angle_deg": 45.0,
        # Thumb tip distance from the index MCP, relative to palm width.
        "thumb_extension_ratio": 0.5,
    },
    "rendering": {
        "target_fps": 60,
        "particle_count": 200,
        "particle_bounds": 3.0,
        "min_object_scale": 0.5,
        "max_object_scale": 2.5,
    },
    "interaction": {
        # Smoothing: 1.0 = raw input, smaller = smoother but laggier.
        "position_alpha": 0.25,
        "scale_alpha": 0.15,
        "intensity_alpha": 0.2,
        # Half-extents of the mapped scene plane.
        "scene_x_extent": 2.0,
        "scene_z_extent": 1.5,
        # Normalized two-hand distance that maps to min/max object scale.
        "two_hand_distance_min": 0.15,
        "two_hand_distance_max": 0.90,
    },
    "logging": {
        "level": "INFO",
    },
}

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def get_model_path() -> Path:
    """Absolute path to the MediaPipe hand landmarker model file."""
    return PROJECT_ROOT / APP_CONFIG["tracking"]["model_path"]
