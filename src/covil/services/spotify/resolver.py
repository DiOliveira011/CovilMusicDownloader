"""Turn a Spotify URL into a downloadable :class:`MediaPreview`.

Each resolved track carries Spotify metadata and a ``ytsearch1:`` source URL, so
the existing YouTube engine downloads the best matching audio while the file is
tagged with Spotify's richer metadata and cover art.
"""

from __future__ import annotations

import re

from covil.core.enums import SourceType
from covil.core.exceptions import SpotifyError, UnsupportedURLError
from covil.core.models import MediaPreview
from covil.services.spotify.client import SpotifyClient
from covil.services.url import classify_url

_SPOTIFY_ID = re.compile(r"/(track|album|playlist)/([A-Za-z0-9]+)", re.I)


class SpotifyResolver:
    """Builds previews for Spotify tracks, albums and playlists."""

    def __init__(self, client: SpotifyClient) -> None:
        self._client = client

    def preview(self, url: str) -> MediaPreview:
        """Resolve ``url`` into a :class:`MediaPreview`.

        Raises:
            UnsupportedURLError: For unrecognised or unsupported Spotify links.
            SpotifyError: For API/credential failures.
        """
        source_type = classify_url(url)
        if source_type is SourceType.SPOTIFY_LIKED:
            raise UnsupportedURLError(
                "Spotify liked songs require account login.",
                user_message=(
                    "Downloading your Spotify Liked Songs requires logging in "
                    "with your account, which isn't available yet."
                ),
            )

        kind, spotify_id = self._parse(url)
        if kind == "track":
            track = self._client.get_track(spotify_id)
            return MediaPreview(
                source_type=SourceType.SPOTIFY_TRACK,
                title=track.title,
                author=track.primary_artist,
                source_url=url,
                thumbnail_url=track.thumbnail_url,
                tracks=[track],
                total_duration_seconds=track.duration_seconds,
            )
        if kind == "album":
            name, tracks = self._client.get_album(spotify_id)
            return self._collection_preview(
                SourceType.SPOTIFY_ALBUM, name, url, tracks
            )
        if kind == "playlist":
            name, tracks = self._client.get_playlist(spotify_id)
            return self._collection_preview(
                SourceType.SPOTIFY_PLAYLIST, name, url, tracks
            )
        raise UnsupportedURLError("Unsupported Spotify link.")

    # -- Helpers ------------------------------------------------------------
    def _collection_preview(
        self,
        source_type: SourceType,
        name: str,
        url: str,
        tracks: list,
    ) -> MediaPreview:
        if not tracks:
            raise SpotifyError(
                "No tracks found.",
                user_message="This Spotify collection appears to be empty.",
            )
        author = tracks[0].primary_artist if tracks else None
        total_duration = sum(t.duration_seconds or 0 for t in tracks) or None
        return MediaPreview(
            source_type=source_type,
            title=name,
            author=author,
            source_url=url,
            thumbnail_url=tracks[0].thumbnail_url if tracks else None,
            tracks=tracks,
            total_duration_seconds=total_duration,
        )

    @staticmethod
    def _parse(url: str) -> tuple[str, str]:
        match = _SPOTIFY_ID.search(url)
        if not match:
            raise UnsupportedURLError("Could not parse the Spotify link.")
        return match.group(1).lower(), match.group(2)
