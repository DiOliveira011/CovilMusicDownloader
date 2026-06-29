"""Tests for URL classification."""

from __future__ import annotations

import pytest

from covil.core.enums import SourceType
from covil.services.url import classify_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", SourceType.YOUTUBE_VIDEO),
        ("https://youtu.be/dQw4w9WgXcQ", SourceType.YOUTUBE_VIDEO),
        ("https://www.youtube.com/playlist?list=PL123", SourceType.YOUTUBE_PLAYLIST),
        (
            "https://www.youtube.com/watch?v=abc&list=PL123",
            SourceType.YOUTUBE_PLAYLIST,
        ),
        ("https://www.youtube.com/@SomeChannel", SourceType.YOUTUBE_CHANNEL),
        ("https://open.spotify.com/track/abc123", SourceType.SPOTIFY_TRACK),
        ("https://open.spotify.com/album/abc123", SourceType.SPOTIFY_ALBUM),
        ("https://open.spotify.com/playlist/abc123", SourceType.SPOTIFY_PLAYLIST),
        (
            "https://open.spotify.com/collection/tracks",
            SourceType.SPOTIFY_LIKED,
        ),
        ("https://example.com/whatever", SourceType.UNKNOWN),
        ("", SourceType.UNKNOWN),
    ],
)
def test_classify_url(url: str, expected: SourceType) -> None:
    assert classify_url(url) == expected


def test_source_type_helpers() -> None:
    assert SourceType.SPOTIFY_ALBUM.is_spotify
    assert SourceType.SPOTIFY_ALBUM.is_collection
    assert SourceType.YOUTUBE_VIDEO.is_youtube
    assert not SourceType.YOUTUBE_VIDEO.is_collection
