"""Smoke tests for the central configuration."""

from __future__ import annotations

from handfx import config


def test_app_config_has_required_sections() -> None:
    for section in ("camera", "tracking", "gesture", "rendering", "logging"):
        assert section in config.APP_CONFIG


def test_model_path_is_absolute_and_inside_project() -> None:
    path = config.get_model_path()
    assert path.is_absolute()
    assert config.PROJECT_ROOT in path.parents
