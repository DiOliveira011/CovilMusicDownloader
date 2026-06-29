"""Extract metadata from YouTube URLs to build previews and track lists.

No audio is downloaded here — this only fetches information so the UI can show
a preview card before the user commits to a download.
"""

from __future__ import annotations

from typing import Any

from covil.core.enums import SourceType
from covil.core.models import MediaPreview, TrackInfo
from covil.services.url import classify_url
from covil.services.youtube.common import (
    artist_from_info,
    base_ydl_options,
    best_thumbnail,
    translate_error,
)
from covil.utils.logger import get_logger

_log = get_logger("services.youtube.extractor")


class YouTubeExtractor:
    """Fetches metadata for YouTube videos, playlists and channels."""

    def preview(self, url: str) -> MediaPreview:
        """Build a :class:`MediaPreview` for ``url`` without downloading.

        Raises:
            YouTubeError / NetworkError: If extraction fails.
        """
        source_type = classify_url(url)
        is_collection = source_type in (
            SourceType.YOUTUBE_PLAYLIST,
            SourceType.YOUTUBE_CHANNEL,
        )
        try:
            info = self._extract(url, flat=is_collection)
        except Exception as exc:  # noqa: BLE001 - translated below
            _log.warning("Preview extraction failed for %s: %s", url, exc)
            raise translate_error(exc) from exc

        if info.get("_type") == "playlist" or "entries" in info:
            return self._build_collection_preview(info, url, source_type)
        return self._build_single_preview(info, url)

    def extract_track(self, url: str) -> TrackInfo:
        """Fully extract a single video into a :class:`TrackInfo`."""
        try:
            info = self._extract(url, flat=False)
        except Exception as exc:  # noqa: BLE001
            raise translate_error(exc) from exc
        return self._info_to_track(info)

    # -- yt-dlp ------------------------------------------------------------
    def _extract(self, url: str, *, flat: bool) -> dict[str, Any]:
        from yt_dlp import YoutubeDL

        options = base_ydl_options()
        options["skip_download"] = True
        if flat:
            options["extract_flat"] = "in_playlist"

        with YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=False)
        if not info:
            raise ValueError("No information returned for this URL.")
        return info

    # -- Builders -----------------------------------------------------------
    def _build_collection_preview(
        self, info: dict[str, Any], url: str, source_type: SourceType
    ) -> MediaPreview:
        entries = [e for e in info.get("entries", []) if e]
        total = len(entries)
        tracks: list[TrackInfo] = []
        for index, entry in enumerate(entries, start=1):
            track = self._info_to_track(entry)
            track.track_number = index
            track.total_tracks = total
            track.source_type = source_type
            tracks.append(track)

        total_duration = sum(t.duration_seconds or 0 for t in tracks) or None
        return MediaPreview(
            source_type=source_type,
            title=info.get("title") or "YouTube Playlist",
            author=info.get("uploader") or info.get("channel"),
            source_url=info.get("webpage_url") or url,
            thumbnail_url=best_thumbnail(info)
            or (tracks[0].thumbnail_url if tracks else None),
            tracks=tracks,
            total_duration_seconds=total_duration,
        )

    def _build_single_preview(self, info: dict[str, Any], url: str) -> MediaPreview:
        track = self._info_to_track(info)
        return MediaPreview(
            source_type=SourceType.YOUTUBE_VIDEO,
            title=track.title,
            author=track.primary_artist,
            source_url=track.source_url or url,
            thumbnail_url=track.thumbnail_url,
            tracks=[track],
            total_duration_seconds=track.duration_seconds,
        )

    def _info_to_track(self, info: dict[str, Any]) -> TrackInfo:
        url = (
            info.get("webpage_url")
            or info.get("url")
            or info.get("original_url")
            or (f"https://www.youtube.com/watch?v={info['id']}" if info.get("id") else None)
        )
        return TrackInfo(
            title=info.get("title") or "Unknown Title",
            artists=artist_from_info(info),
            album=info.get("album"),
            duration_seconds=_as_float(info.get("duration")),
            thumbnail_url=best_thumbnail(info),
            source_url=url,
            source_id=info.get("id"),
            source_type=SourceType.YOUTUBE_VIDEO,
            year=_year_from_info(info),
        )


def _as_float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _year_from_info(info: dict[str, Any]) -> int | None:
    release = info.get("release_year")
    if release:
        try:
            return int(release)
        except (TypeError, ValueError):
            pass
    upload_date = info.get("upload_date")  # YYYYMMDD
    if isinstance(upload_date, str) and len(upload_date) >= 4:
        try:
            return int(upload_date[:4])
        except ValueError:
            return None
    return None
