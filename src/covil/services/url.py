"""URL classification.

Determines the :class:`~covil.core.enums.SourceType` of a pasted URL so the rest
of the app can pick the right extractor without trial and error.
"""

from __future__ import annotations

import re

from covil.core.enums import SourceType

_YOUTUBE_HOSTS = re.compile(r"(?:^|\.)(youtube\.com|youtu\.be|music\.youtube\.com)$", re.I)
_SPOTIFY_HOSTS = re.compile(r"(?:^|\.)(open\.spotify\.com|spotify\.com)$", re.I)

_SPOTIFY_KIND = re.compile(r"/(track|album|playlist)/([A-Za-z0-9]+)", re.I)


def classify_url(url: str) -> SourceType:
    """Return the :class:`SourceType` for ``url``.

    Recognises YouTube videos/playlists/channels and Spotify
    tracks/albums/playlists/liked-songs. Returns
    :attr:`SourceType.UNKNOWN` for anything else.
    """
    from urllib.parse import parse_qs, urlparse

    text = (url or "").strip()
    if not text:
        return SourceType.UNKNOWN

    parsed = urlparse(text if "://" in text else f"https://{text}")
    host = parsed.netloc.lower()
    path = parsed.path

    if _YOUTUBE_HOSTS.search(host):
        return _classify_youtube(parsed.path, parse_qs(parsed.query))
    if _SPOTIFY_HOSTS.search(host):
        return _classify_spotify(path)
    return SourceType.UNKNOWN


def _classify_youtube(path: str, query: dict[str, list[str]]) -> SourceType:
    if "list" in query and "v" not in query:
        return SourceType.YOUTUBE_PLAYLIST
    if path.startswith(("/playlist",)):
        return SourceType.YOUTUBE_PLAYLIST
    if path.startswith(("/channel/", "/c/", "/user/", "/@")):
        return SourceType.YOUTUBE_CHANNEL
    if "list" in query:
        # A watch URL that also carries a playlist: treat as playlist intent.
        return SourceType.YOUTUBE_PLAYLIST
    return SourceType.YOUTUBE_VIDEO


def _classify_spotify(path: str) -> SourceType:
    if "collection/tracks" in path:
        return SourceType.SPOTIFY_LIKED
    match = _SPOTIFY_KIND.search(path)
    if not match:
        return SourceType.UNKNOWN
    return {
        "track": SourceType.SPOTIFY_TRACK,
        "album": SourceType.SPOTIFY_ALBUM,
        "playlist": SourceType.SPOTIFY_PLAYLIST,
    }[match.group(1).lower()]
