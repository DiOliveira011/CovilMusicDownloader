"""Static, compile-time constants for the application.

Values here never change at runtime. Anything user-configurable lives in
:mod:`covil.config.settings` instead.
"""

from __future__ import annotations

from typing import Final

# --- Application identity --------------------------------------------------
APP_NAME: Final[str] = "Covil Music Downloader"
APP_SLUG: Final[str] = "CovilMusicDownloader"
APP_VERSION: Final[str] = "1.0.0"
APP_AUTHOR: Final[str] = "Covil"
APP_REPOSITORY: Final[str] = "https://github.com/covil/covil-music-downloader"
APP_DESCRIPTION: Final[str] = (
    "Download music and playlists from YouTube and Spotify."
)

# --- Filenames -------------------------------------------------------------
CONFIG_FILENAME: Final[str] = "config.json"
DATABASE_FILENAME: Final[str] = "covil.db"
LOG_FILENAME: Final[str] = "covil.log"

# --- Networking ------------------------------------------------------------
USER_AGENT: Final[str] = f"{APP_SLUG}/{APP_VERSION}"
HTTP_TIMEOUT_SECONDS: Final[float] = 20.0

# --- Download engine defaults ---------------------------------------------
DEFAULT_MAX_CONCURRENT_DOWNLOADS: Final[int] = 3
MAX_ALLOWED_CONCURRENT_DOWNLOADS: Final[int] = 8
DEFAULT_AUDIO_QUALITY_KBPS: Final[int] = 320
YOUTUBE_SEARCH_PREFIX: Final[str] = "ytsearch"

# --- Logging ---------------------------------------------------------------
LOG_MAX_BYTES: Final[int] = 2 * 1024 * 1024  # 2 MiB per file
LOG_BACKUP_COUNT: Final[int] = 5
