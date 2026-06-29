"""Immutable and mutable domain models.

These dataclasses are the data structures passed between the services layer and
the UI. They contain no behaviour that performs I/O.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime

from covil.core.enums import AudioFormat, DownloadStatus, SourceType


@dataclass(slots=True)
class TrackInfo:
    """A single, resolvable piece of audio (a song or a video's audio).

    A ``TrackInfo`` may originate from YouTube (already has ``source_url``) or
    from Spotify (``source_url`` may be empty until resolved to a YouTube URL).
    """

    title: str
    artists: list[str] = field(default_factory=list)
    album: str | None = None
    duration_seconds: float | None = None
    thumbnail_url: str | None = None
    source_url: str | None = None
    source_id: str | None = None
    source_type: SourceType = SourceType.UNKNOWN
    track_number: int | None = None
    total_tracks: int | None = None
    year: int | None = None

    @property
    def primary_artist(self) -> str:
        """First credited artist, or ``"Unknown Artist"`` if none."""
        return self.artists[0] if self.artists else "Unknown Artist"

    @property
    def joined_artists(self) -> str:
        """All artists joined for display, e.g. ``"A, B & C"``."""
        if not self.artists:
            return "Unknown Artist"
        if len(self.artists) == 1:
            return self.artists[0]
        return ", ".join(self.artists[:-1]) + " & " + self.artists[-1]

    @property
    def display_title(self) -> str:
        """``"Artist - Title"`` style label for lists."""
        return f"{self.primary_artist} - {self.title}"

    @property
    def search_query(self) -> str:
        """Query used to find this track on YouTube."""
        return f"{self.primary_artist} {self.title}".strip()


@dataclass(slots=True)
class MediaPreview:
    """Metadata gathered for a URL *before* downloading anything.

    Powers the Home preview card (cover, title, author, count, duration).
    """

    source_type: SourceType
    title: str
    source_url: str
    author: str | None = None
    thumbnail_url: str | None = None
    tracks: list[TrackInfo] = field(default_factory=list)
    total_duration_seconds: float | None = None

    @property
    def track_count(self) -> int:
        return len(self.tracks)

    @property
    def is_collection(self) -> bool:
        return self.source_type.is_collection or self.track_count > 1

    def estimated_size_bytes(self, audio_format: AudioFormat, quality_kbps: int) -> int:
        """Rough estimate of the total download size on disk.

        Uses average bitrate heuristics per format. Intended only for display.
        """
        duration = self.total_duration_seconds
        if duration is None:
            duration = sum(t.duration_seconds or 0 for t in self.tracks)
        if not duration:
            return 0

        if audio_format is AudioFormat.MP4:
            bitrate_kbps = 4000  # ~1080p H.264 video + audio, rough average
        elif audio_format is AudioFormat.WAV:
            bitrate_kbps = 1411  # 16-bit / 44.1 kHz stereo PCM
        elif audio_format is AudioFormat.FLAC:
            bitrate_kbps = 900  # typical lossless average
        else:
            bitrate_kbps = max(quality_kbps, 64)
        return int(duration * bitrate_kbps * 1000 / 8)


@dataclass(slots=True)
class SearchResult:
    """A single YouTube search hit shown in the Search view."""

    video_id: str
    title: str
    url: str
    uploader: str | None = None
    duration_seconds: float | None = None
    thumbnail_url: str | None = None
    view_count: int | None = None

    def to_track(self) -> TrackInfo:
        """Adapt this search hit into a downloadable :class:`TrackInfo`."""
        return TrackInfo(
            title=self.title,
            artists=[self.uploader] if self.uploader else [],
            duration_seconds=self.duration_seconds,
            thumbnail_url=self.thumbnail_url,
            source_url=self.url,
            source_id=self.video_id,
            source_type=SourceType.YOUTUBE_VIDEO,
        )


@dataclass(slots=True)
class DownloadRequest:
    """A user's request to download one preview's worth of tracks."""

    preview: MediaPreview
    audio_format: AudioFormat
    quality_kbps: int
    destination_dir: str
    embed_metadata: bool = True
    embed_thumbnail: bool = True

    @property
    def collection_name(self) -> str | None:
        """Subfolder name for collections (playlists/albums), else ``None``."""
        return self.preview.title if self.preview.is_collection else None


@dataclass(slots=True)
class DownloadProgress:
    """A point-in-time snapshot of a single download's progress."""

    status: DownloadStatus = DownloadStatus.QUEUED
    downloaded_bytes: int = 0
    total_bytes: int | None = None
    speed_bps: float | None = None
    eta_seconds: float | None = None
    filename: str | None = None

    @property
    def percent(self) -> float:
        """Completion fraction in the inclusive range ``[0.0, 1.0]``."""
        if not self.total_bytes:
            return 0.0
        return min(self.downloaded_bytes / self.total_bytes, 1.0)


@dataclass(slots=True)
class DownloadTask:
    """A unit of work in the download queue: one track to one file."""

    track: TrackInfo
    audio_format: AudioFormat
    quality_kbps: int
    destination_dir: str
    collection_name: str | None = None
    embed_metadata: bool = True
    embed_thumbnail: bool = True
    index: int = 1
    total: int = 1

    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: DownloadStatus = DownloadStatus.QUEUED
    progress: DownloadProgress = field(default_factory=DownloadProgress)
    output_path: str | None = None
    error: str | None = None
    created_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )

    @property
    def label(self) -> str:
        """Display label for the queue list."""
        return self.track.display_title


@dataclass(slots=True)
class DownloadResult:
    """The outcome of attempting a :class:`DownloadTask`."""

    task_id: str
    title: str
    success: bool
    output_path: str | None = None
    error: str | None = None
    elapsed_seconds: float | None = None


@dataclass(slots=True)
class HistoryEntry:
    """A persisted record of a completed download."""

    title: str
    artist: str
    source: str
    source_type: SourceType
    audio_format: AudioFormat
    file_path: str
    source_url: str | None = None
    file_size_bytes: int | None = None
    duration_seconds: float | None = None
    downloaded_at: datetime = field(
        default_factory=lambda: datetime.now(UTC)
    )
    id: int | None = None


@dataclass(slots=True)
class LibraryItem:
    """An audio file discovered while scanning the downloads folder."""

    path: str
    title: str
    artist: str = "Unknown Artist"
    album: str | None = None
    audio_format: AudioFormat = AudioFormat.MP3
    duration_seconds: float | None = None
    size_bytes: int | None = None
    track_number: int | None = None
    year: int | None = None
    has_cover: bool = False


@dataclass(slots=True)
class FavoriteEntry:
    """A user-favourited track."""

    title: str
    artist: str = "Unknown Artist"
    source_url: str | None = None
    file_path: str | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    id: int | None = None

    @property
    def key(self) -> tuple[str, str]:
        """Stable identity used to de-duplicate favourites."""
        return (self.title, self.artist)

    @property
    def display_title(self) -> str:
        return f"{self.artist} — {self.title}"
