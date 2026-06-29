"""Search YouTube directly (no browser) and return lightweight results."""

from __future__ import annotations

from typing import Any

from covil.config.constants import YOUTUBE_SEARCH_PREFIX
from covil.core.models import SearchResult
from covil.services.youtube.common import (
    base_ydl_options,
    best_thumbnail,
    translate_error,
)
from covil.utils.logger import get_logger

_log = get_logger("services.youtube.search")


class YouTubeSearchService:
    """Performs ``ytsearch`` queries and adapts results to the domain model."""

    def search(self, query: str, *, limit: int = 20) -> list[SearchResult]:
        """Return up to ``limit`` YouTube results for ``query``.

        Returns an empty list for blank queries. Raises a friendly error on
        network failure.
        """
        cleaned = query.strip()
        if not cleaned:
            return []

        search_term = f"{YOUTUBE_SEARCH_PREFIX}{max(1, limit)}:{cleaned}"
        try:
            info = self._run_search(search_term)
        except Exception as exc:  # noqa: BLE001
            _log.warning("Search failed for %r: %s", cleaned, exc)
            raise translate_error(exc) from exc

        entries = info.get("entries", []) if info else []
        return [self._entry_to_result(e) for e in entries if e]

    def best_match(self, query: str) -> SearchResult | None:
        """Return the single best YouTube match for ``query`` (used by Spotify)."""
        results = self.search(query, limit=1)
        return results[0] if results else None

    # -- Internals ----------------------------------------------------------
    def _run_search(self, search_term: str) -> dict[str, Any]:
        from yt_dlp import YoutubeDL

        options = base_ydl_options()
        options["skip_download"] = True
        options["extract_flat"] = True
        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(search_term, download=False)
        return info or {}

    def _entry_to_result(self, entry: dict[str, Any]) -> SearchResult:
        video_id = entry.get("id", "")
        url = entry.get("url") or entry.get("webpage_url") or (
            f"https://www.youtube.com/watch?v={video_id}" if video_id else ""
        )
        return SearchResult(
            video_id=video_id,
            title=entry.get("title") or "Unknown Title",
            url=url,
            uploader=entry.get("uploader") or entry.get("channel"),
            duration_seconds=_as_float(entry.get("duration")),
            thumbnail_url=best_thumbnail(entry),
            view_count=_as_int(entry.get("view_count")),
        )


def _as_float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None
