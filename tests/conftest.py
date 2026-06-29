"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from covil.config.paths import AppPaths


@pytest.fixture()
def app_paths(tmp_path: Path) -> AppPaths:
    """An :class:`AppPaths` rooted entirely under a temporary directory."""
    data = tmp_path / "data"
    return AppPaths(
        bundle_root=tmp_path,
        data_dir=data,
        logs_dir=data / "logs",
        cache_dir=data / "cache",
        assets_dir=tmp_path / "assets",
        config_file=data / "config.json",
        database_file=data / "covil.db",
        default_downloads_dir=tmp_path / "downloads",
    )
