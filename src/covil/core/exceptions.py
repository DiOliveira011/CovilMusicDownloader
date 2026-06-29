"""Application-specific exception hierarchy.

Every error the application raises intentionally derives from :class:`CovilError`
so that the UI can catch a single base type and present a friendly message
without ever crashing.
"""

from __future__ import annotations


class CovilError(Exception):
    """Base class for all Covil Music Downloader errors.

    Args:
        message: Technical message for logs.
        user_message: Optional friendlier message for end users. Falls back to
            ``message`` when not provided.
    """

    def __init__(self, message: str, *, user_message: str | None = None) -> None:
        super().__init__(message)
        self.user_message: str = user_message or message


class ConfigError(CovilError):
    """Raised when settings cannot be read, written or validated."""


class NetworkError(CovilError):
    """Raised when a network operation fails (no internet, timeouts, etc.)."""


class UnsupportedURLError(CovilError):
    """Raised when a submitted URL is not recognised or supported."""


class DownloadError(CovilError):
    """Raised when a media download fails."""


class FFmpegNotFoundError(CovilError):
    """Raised when FFmpeg is required but cannot be located."""

    def __init__(self, message: str = "FFmpeg was not found.") -> None:
        super().__init__(
            message,
            user_message=(
                "FFmpeg is required to convert audio but was not found. "
                "Install it and set its path in Settings → FFmpeg."
            ),
        )


class MetadataError(CovilError):
    """Raised when audio metadata cannot be written."""


class YouTubeError(CovilError):
    """Raised for YouTube extraction/download problems."""


class SpotifyError(CovilError):
    """Raised for Spotify Web API problems."""


class SpotifyAuthError(SpotifyError):
    """Raised when Spotify credentials are missing or invalid/expired."""

    def __init__(self, message: str = "Spotify authentication failed.") -> None:
        super().__init__(
            message,
            user_message=(
                "Spotify authentication failed. Check your Client ID and "
                "Client Secret in Settings → Spotify."
            ),
        )


class DatabaseError(CovilError):
    """Raised when a database operation fails."""


class PlaybackError(CovilError):
    """Raised when audio playback cannot start or is unavailable."""


class UpdateCheckError(CovilError):
    """Raised when checking for application updates fails."""
