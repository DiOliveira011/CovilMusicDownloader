"""Shared helpers for the YouTube engine (yt-dlp glue, error translation)."""

from __future__ import annotations

from typing import Any

from covil.config.constants import USER_AGENT
from covil.core.exceptions import NetworkError, YouTubeError

# Substrings used to classify yt-dlp error messages into friendly errors.
_PRIVATE_HINTS = ("private video", "private playlist", "sign in", "members-only")
_UNAVAILABLE_HINTS = ("unavailable", "removed", "deleted", "does not exist", "not found")
_NETWORK_HINTS = (
    "failed to resolve",
    "getaddrinfo",
    "connection",
    "timed out",
    "network",
    "urlopen error",
)


def base_ydl_options() -> dict[str, Any]:
    """Return yt-dlp options shared by extraction, search and downloading."""
    return {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "ignoreerrors": False,
        "nocheckcertificate": True,
        "geo_bypass": True,
        "retries": 5,
        "fragment_retries": 5,
        "http_headers": {"User-Agent": USER_AGENT},
    }


def best_thumbnail(info: dict[str, Any]) -> str | None:
    """Pick the highest-resolution thumbnail URL from a yt-dlp info dict."""
    direct = info.get("thumbnail")
    thumbnails = info.get("thumbnails")
    if isinstance(thumbnails, list) and thumbnails:
        def _area(thumb: dict[str, Any]) -> int:
            width = thumb.get("width") or 0
            height = thumb.get("height") or 0
            return int(width) * int(height)

        best = max(thumbnails, key=_area)
        url = best.get("url")
        if url:
            return str(url)
    return str(direct) if direct else None


def artist_from_info(info: dict[str, Any]) -> list[str]:
    """Derive a best-effort artist list from a yt-dlp info dict."""
    for key in ("artist", "creator", "uploader", "channel"):
        value = info.get(key)
        if value:
            if isinstance(value, str):
                # yt-dlp sometimes joins artists with commas.
                return [part.strip() for part in value.split(",") if part.strip()]
            return [str(value)]
    return []


def translate_error(exc: Exception) -> YouTubeError | NetworkError:
    """Convert a raw yt-dlp/extraction exception into a friendly Covil error."""
    message = str(exc)
    lowered = message.lower()

    if any(hint in lowered for hint in _NETWORK_HINTS):
        return NetworkError(
            message,
            user_message="No internet connection or the server is unreachable.",
        )
    if any(hint in lowered for hint in _PRIVATE_HINTS):
        return YouTubeError(
            message,
            user_message="This content is private or requires sign-in.",
        )
    if any(hint in lowered for hint in _UNAVAILABLE_HINTS):
        return YouTubeError(
            message,
            user_message="This video or playlist is unavailable or was removed.",
        )
    return YouTubeError(
        message,
        user_message="Could not process this YouTube link. Please try again.",
    )
