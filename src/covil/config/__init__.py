"""Configuration package: constants, filesystem paths and user settings."""

from __future__ import annotations

from covil.config.paths import AppPaths, get_paths
from covil.config.settings import Settings, SettingsManager, get_settings_manager

__all__ = [
    "AppPaths",
    "get_paths",
    "Settings",
    "SettingsManager",
    "get_settings_manager",
]
