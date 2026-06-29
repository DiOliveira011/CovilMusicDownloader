"""Covil Music Downloader.

A modern desktop application to download music and playlists from YouTube and
Spotify, built with CustomTkinter and yt-dlp following a Clean Architecture.
"""

from __future__ import annotations

from covil.config.constants import APP_NAME, APP_VERSION

__all__ = ["APP_NAME", "APP_VERSION", "__version__"]

__version__ = APP_VERSION
