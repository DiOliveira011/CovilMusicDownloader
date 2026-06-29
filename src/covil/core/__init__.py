"""Core domain layer: enums, models and exceptions.

This package is intentionally free of I/O, UI and third-party service code. It
defines the vocabulary the rest of the application speaks.
"""

from __future__ import annotations

from covil.core.enums import (
    AudioFormat,
    DownloadStatus,
    Language,
    SourceType,
    ThemeMode,
)
from covil.core.exceptions import (
    CovilError,
    DownloadError,
    FFmpegNotFoundError,
    MetadataError,
    NetworkError,
    SpotifyAuthError,
    SpotifyError,
    UnsupportedURLError,
    YouTubeError,
)
from covil.core.models import (
    DownloadProgress,
    DownloadRequest,
    DownloadResult,
    DownloadTask,
    FavoriteEntry,
    HistoryEntry,
    LibraryItem,
    MediaPreview,
    SearchResult,
    TrackInfo,
)

__all__ = [
    # enums
    "AudioFormat",
    "DownloadStatus",
    "Language",
    "SourceType",
    "ThemeMode",
    # exceptions
    "CovilError",
    "DownloadError",
    "FFmpegNotFoundError",
    "MetadataError",
    "NetworkError",
    "SpotifyAuthError",
    "SpotifyError",
    "UnsupportedURLError",
    "YouTubeError",
    # models
    "DownloadProgress",
    "DownloadRequest",
    "DownloadResult",
    "DownloadTask",
    "FavoriteEntry",
    "HistoryEntry",
    "LibraryItem",
    "MediaPreview",
    "SearchResult",
    "TrackInfo",
]
