"""Logging setup shared by every HandFX entry point."""

from __future__ import annotations

import logging

from handfx.config import APP_CONFIG, LOG_FORMAT


def setup_logging() -> None:
    """Configure the root logger once, using the level from APP_CONFIG."""
    level = getattr(logging, str(APP_CONFIG["logging"]["level"]).upper(), logging.INFO)
    root = logging.getLogger()
    if root.handlers:
        root.setLevel(level)
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(LOG_FORMAT, datefmt="%H:%M:%S"))
    root.addHandler(handler)
    root.setLevel(level)
