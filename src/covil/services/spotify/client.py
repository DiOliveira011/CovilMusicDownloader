"""Thin wrapper over Spotipy returning domain :class:`TrackInfo` objects.

Uses the Client Credentials flow, which is enough to read public tracks, albums
and playlists. The wrapper converts Spotify payloads into Covil domain models so
the rest of the app never sees a raw Spotify dict.
"""

from __future__ import annotations

from typing import Any

from covil.config.constants import YOUTUBE_SEARCH_PREFIX
from covil.core.enums import SourceType
from covil.core.exceptions import SpotifyAuthError, SpotifyError
from covil.core.models import TrackInfo
from covil.utils.logger import get_logger

_log = get_logger("services.spotify.client")


class SpotifyClient:
    """Reads Spotify metadata via the Client Credentials flow."""

    def __init__(self, client_id: str, client_secret: str) -> None:
        if not client_id or not client_secret:
            raise SpotifyAuthError("Spotify credentials are not configured.")
        self._client_id = client_id
        self._client_secret = client_secret
        self._spotify: Any | None = None

    # -- Connection ---------------------------------------------------------
    @property
    def _api(self) -> Any:
        if self._spotify is None:
            try:
                import spotipy
                from spotipy.oauth2 import SpotifyClientCredentials
            except ImportError as exc:  # pragma: no cover
                raise SpotifyError("Spotipy is not installed.") from exc
            try:
                auth = SpotifyClientCredentials(
                    client_id=self._client_id,
                    client_secret=self._client_secret,
                )
                self._spotify = spotipy.Spotify(
                    auth_manager=auth, requests_timeout=20, retries=3
                )
            except Exception as exc:  # noqa: BLE001
                raise SpotifyAuthError(str(exc)) from exc
        return self._spotify

    def verify(self) -> bool:
        """Return ``True`` if the credentials authenticate successfully."""
        try:
            self._api.search(q="test", type="track", limit=1)
            return True
        except Exception as exc:  # noqa: BLE001
            _log.warning("Spotify credential check failed: %s", exc)
            return False

    # -- Reads --------------------------------------------------------------
    def get_track(self, track_id: str) -> TrackInfo:
        """Fetch a single track."""
        try:
            data = self._api.track(track_id)
        except Exception as exc:  # noqa: BLE001
            raise self._translate(exc) from exc
        return self._to_track(data, SourceType.SPOTIFY_TRACK)

    def get_album(self, album_id: str) -> tuple[str, list[TrackInfo]]:
        """Return ``(album_name, tracks)`` for an album."""
        try:
            album = self._api.album(album_id)
        except Exception as exc:  # noqa: BLE001
            raise self._translate(exc) from exc

        name = album.get("name", "Spotify Album")
        images = album.get("images", [])
        year = _year(album.get("release_date"))
        items = album.get("tracks", {}).get("items", [])
        items += self._drain(album.get("tracks", {}))

        total = len(items)
        tracks: list[TrackInfo] = []
        for index, item in enumerate(items, start=1):
            track = self._to_track(
                item, SourceType.SPOTIFY_ALBUM, album_name=name, images=images
            )
            track.track_number = item.get("track_number") or index
            track.total_tracks = total
            track.year = track.year or year
            tracks.append(track)
        return name, tracks

    def get_playlist(self, playlist_id: str) -> tuple[str, list[TrackInfo]]:
        """Return ``(playlist_name, tracks)`` for a playlist."""
        try:
            playlist = self._api.playlist(playlist_id)
        except Exception as exc:  # noqa: BLE001
            raise self._translate(exc) from exc

        name = playlist.get("name", "Spotify Playlist")
        tracks_block = playlist.get("tracks", {})
        items = list(tracks_block.get("items", []))
        items += self._drain(tracks_block)

        tracks: list[TrackInfo] = []
        for index, item in enumerate(items, start=1):
            track_data = item.get("track") if isinstance(item, dict) else None
            if not track_data:
                continue
            track = self._to_track(track_data, SourceType.SPOTIFY_PLAYLIST)
            track.track_number = index
            track.total_tracks = len(items)
            tracks.append(track)
        return name, tracks

    # -- Pagination ---------------------------------------------------------
    def _drain(self, page: dict[str, Any]) -> list[dict[str, Any]]:
        """Follow ``next`` links to collect every remaining page item."""
        collected: list[dict[str, Any]] = []
        while page.get("next"):
            try:
                page = self._api.next(page)
            except Exception as exc:  # noqa: BLE001
                _log.warning("Spotify pagination stopped early: %s", exc)
                break
            collected.extend(page.get("items", []))
        return collected

    # -- Mapping ------------------------------------------------------------
    def _to_track(
        self,
        data: dict[str, Any],
        source_type: SourceType,
        *,
        album_name: str | None = None,
        images: list[dict[str, Any]] | None = None,
    ) -> TrackInfo:
        artists = [a.get("name", "") for a in data.get("artists", []) if a.get("name")]
        album = data.get("album") or {}
        resolved_album = album_name or album.get("name")
        resolved_images = images or album.get("images") or []
        thumbnail = resolved_images[0]["url"] if resolved_images else None
        duration_ms = data.get("duration_ms")
        title = data.get("name", "Unknown Title")
        query = f"{artists[0] if artists else ''} {title}".strip()

        return TrackInfo(
            title=title,
            artists=artists,
            album=resolved_album,
            duration_seconds=(duration_ms / 1000.0) if duration_ms else None,
            thumbnail_url=thumbnail,
            # yt-dlp resolves this search to the best matching audio at download.
            source_url=f"{YOUTUBE_SEARCH_PREFIX}1:{query}",
            source_id=data.get("id"),
            source_type=source_type,
            track_number=data.get("track_number"),
            year=_year(album.get("release_date")),
        )

    @staticmethod
    def _translate(exc: Exception) -> SpotifyError:
        message = str(exc)
        if "401" in message or "token" in message.lower():
            return SpotifyAuthError(message)
        return SpotifyError(
            message,
            user_message="Could not read this Spotify link. Check it is public.",
        )


def _year(release_date: str | None) -> int | None:
    if not release_date:
        return None
    try:
        return int(str(release_date)[:4])
    except ValueError:
        return None
