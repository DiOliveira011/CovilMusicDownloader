"""Enumerations shared across the whole application."""

from __future__ import annotations

from enum import Enum


class AudioFormat(str, Enum):
    """Supported output formats.

    Despite the historical name, this covers both audio containers (MP3/FLAC/WAV)
    and a video container (MP4). Use :attr:`is_video` / :attr:`is_audio` to
    branch on the kind of output.
    """

    MP3 = "mp3"
    FLAC = "flac"
    WAV = "wav"
    MP4 = "mp4"

    @property
    def extension(self) -> str:
        """File extension (without the dot)."""
        return self.value

    @property
    def is_video(self) -> bool:
        """Whether this format produces a video file (download video + audio)."""
        return self is AudioFormat.MP4

    @property
    def is_audio(self) -> bool:
        """Whether this format produces an audio-only file."""
        return not self.is_video

    @property
    def is_lossless(self) -> bool:
        """Whether the format preserves the source without lossy compression."""
        return self in (AudioFormat.FLAC, AudioFormat.WAV)

    @property
    def supports_quality(self) -> bool:
        """Whether the MP3 bitrate/quality setting is meaningful for this format."""
        return self is AudioFormat.MP3

    @property
    def display_name(self) -> str:
        """Human-friendly label for the UI."""
        return {
            AudioFormat.MP3: "MP3 (compact)",
            AudioFormat.FLAC: "FLAC (lossless)",
            AudioFormat.WAV: "WAV (uncompressed)",
            AudioFormat.MP4: "MP4 (video)",
        }[self]

    @classmethod
    def from_value(cls, value: str, default: AudioFormat) -> AudioFormat:
        """Parse ``value`` case-insensitively, falling back to ``default``."""
        try:
            return cls(value.lower())
        except ValueError:
            return default


class DownloadStatus(str, Enum):
    """Lifecycle states of a single download task."""

    QUEUED = "queued"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"

    @property
    def is_terminal(self) -> bool:
        """Whether no further state transitions are expected."""
        return self in (
            DownloadStatus.COMPLETED,
            DownloadStatus.FAILED,
            DownloadStatus.CANCELLED,
            DownloadStatus.SKIPPED,
        )

    @property
    def is_active(self) -> bool:
        """Whether the task currently occupies a worker slot."""
        return self in (DownloadStatus.RUNNING, DownloadStatus.PAUSED)


class SourceType(str, Enum):
    """Origin/kind of a URL or request the user submitted."""

    YOUTUBE_VIDEO = "youtube_video"
    YOUTUBE_PLAYLIST = "youtube_playlist"
    YOUTUBE_CHANNEL = "youtube_channel"
    YOUTUBE_SEARCH = "youtube_search"
    SPOTIFY_TRACK = "spotify_track"
    SPOTIFY_ALBUM = "spotify_album"
    SPOTIFY_PLAYLIST = "spotify_playlist"
    SPOTIFY_LIKED = "spotify_liked"
    UNKNOWN = "unknown"

    @property
    def is_spotify(self) -> bool:
        return self.value.startswith("spotify")

    @property
    def is_youtube(self) -> bool:
        return self.value.startswith("youtube")

    @property
    def is_collection(self) -> bool:
        """Whether the source expands into multiple tracks."""
        return self in (
            SourceType.YOUTUBE_PLAYLIST,
            SourceType.YOUTUBE_CHANNEL,
            SourceType.SPOTIFY_ALBUM,
            SourceType.SPOTIFY_PLAYLIST,
            SourceType.SPOTIFY_LIKED,
        )


class ThemeMode(str, Enum):
    """Appearance mode for the UI."""

    DARK = "dark"
    LIGHT = "light"
    SYSTEM = "system"


class Language(str, Enum):
    """Supported interface languages."""

    EN = "en"
    PT_BR = "pt_br"

    @property
    def display_name(self) -> str:
        return {Language.EN: "English", Language.PT_BR: "Português (Brasil)"}[self]
