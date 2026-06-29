"""Filesystem path resolution.

Centralises every path the application needs so that no other module has to
guess where data lives. Works transparently whether the app runs from source
or from a frozen PyInstaller bundle.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from covil.config.constants import (
    APP_SLUG,
    CONFIG_FILENAME,
    DATABASE_FILENAME,
)


def _is_frozen() -> bool:
    """Return ``True`` when running inside a PyInstaller bundle."""
    return getattr(sys, "frozen", False)


def _bundle_root() -> Path:
    """Directory containing bundled, read-only resources (assets, themes)."""
    if _is_frozen():
        # PyInstaller extracts data files to ``sys._MEIPASS``.
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    # ``paths.py`` lives at src/covil/config/paths.py -> project root is 4 up.
    return Path(__file__).resolve().parents[3]


def _user_data_root() -> Path:
    """Writable, per-user directory for config, database and logs."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base) / APP_SLUG
    # macOS / Linux fallbacks.
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / APP_SLUG
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        return Path(xdg) / APP_SLUG
    return Path.home() / ".local" / "share" / APP_SLUG


def _default_downloads_root() -> Path:
    """Default destination folder for downloaded audio."""
    music = Path.home() / "Music"
    return music / "Covil Music Downloader"


@dataclass(frozen=True, slots=True)
class AppPaths:
    """Immutable bundle of every directory/file the application relies on.

    Attributes:
        bundle_root: Read-only location of packaged resources.
        data_dir: Writable root for user data (config, db, logs).
        logs_dir: Directory holding rotating log files.
        cache_dir: Directory for transient files (thumbnails, temp audio).
        assets_dir: Packaged assets (icons, themes).
        config_file: Path to the JSON settings file.
        database_file: Path to the SQLite database.
        default_downloads_dir: Default download destination.
    """

    bundle_root: Path
    data_dir: Path
    logs_dir: Path
    cache_dir: Path
    assets_dir: Path
    config_file: Path
    database_file: Path
    default_downloads_dir: Path

    def ensure_writable_dirs(self) -> None:
        """Create every writable directory this app needs, if missing."""
        for directory in (
            self.data_dir,
            self.logs_dir,
            self.cache_dir,
            self.default_downloads_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def asset(self, *parts: str) -> Path:
        """Build a path to a bundled asset, e.g. ``paths.asset('icons', 'app.png')``."""
        return self.assets_dir.joinpath(*parts)


@lru_cache(maxsize=1)
def get_paths() -> AppPaths:
    """Return the application's resolved :class:`AppPaths` (cached singleton)."""
    bundle_root = _bundle_root()
    data_dir = _user_data_root()
    paths = AppPaths(
        bundle_root=bundle_root,
        data_dir=data_dir,
        logs_dir=data_dir / "logs",
        cache_dir=data_dir / "cache",
        assets_dir=bundle_root / "assets",
        config_file=data_dir / CONFIG_FILENAME,
        database_file=data_dir / DATABASE_FILENAME,
        default_downloads_dir=_default_downloads_root(),
    )
    return paths
