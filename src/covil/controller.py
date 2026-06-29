"""Application controller — the single facade the GUI talks to.

This is the composition root for the services layer. It wires together
extraction, search, the download queue, history and (optionally) Spotify, and
exposes a small, UI-friendly API. The GUI never imports a service directly; it
calls methods here. All methods are synchronous and safe to call from a worker
thread — the GUI is responsible for running them off the UI thread and
marshalling results back.
"""

from __future__ import annotations

import os

from covil.config.settings import Settings, SettingsManager
from covil.core.enums import AudioFormat, SourceType
from covil.core.exceptions import CovilError, SpotifyAuthError
from covil.core.models import (
    DownloadRequest,
    DownloadResult,
    DownloadTask,
    FavoriteEntry,
    HistoryEntry,
    MediaPreview,
    SearchResult,
    TrackInfo,
)
from covil.database.repositories import FavoritesRepository, HistoryRepository
from covil.services.ffmpeg.locator import FFmpegLocator
from covil.services.library.scanner import LibraryScanner
from covil.services.queue.manager import (
    DownloadObserver,
    DownloadQueueManager,
    QueueEvent,
    QueueEventKind,
)
from covil.services.spotify.client import SpotifyClient
from covil.services.spotify.resolver import SpotifyResolver
from covil.services.updater import UpdateInfo, UpdateService
from covil.services.url import classify_url
from covil.services.youtube.downloader import YouTubeDownloader
from covil.services.youtube.extractor import YouTubeExtractor
from covil.services.youtube.search import YouTubeSearchService
from covil.utils.logger import get_logger

_log = get_logger("controller")


class AppController:
    """Coordinates services and presents a cohesive API to the UI."""

    def __init__(
        self,
        settings_manager: SettingsManager,
        history_repository: HistoryRepository,
        favorites_repository: FavoritesRepository,
    ) -> None:
        self._settings_manager = settings_manager
        self._history = history_repository
        self._favorites = favorites_repository
        self._updater = UpdateService()

        settings = settings_manager.current
        self._ffmpeg_locator = FFmpegLocator(settings.ffmpeg_path)
        ffmpeg_info = self._ffmpeg_locator.locate()

        self._extractor = YouTubeExtractor()
        self._search = YouTubeSearchService()
        self._downloader = YouTubeDownloader(ffmpeg_info)
        self._library = LibraryScanner()
        self._queue = DownloadQueueManager(
            self._downloader, max_workers=settings.max_concurrent_downloads
        )
        self._queue.subscribe(self._on_queue_event)

        self._spotify_resolver: SpotifyResolver | None = None
        settings_manager.add_listener(self._on_settings_changed)

    # -- Accessors ----------------------------------------------------------
    @property
    def settings(self) -> Settings:
        return self._settings_manager.current

    @property
    def settings_manager(self) -> SettingsManager:
        return self._settings_manager

    @property
    def queue(self) -> DownloadQueueManager:
        return self._queue

    def ffmpeg_available(self) -> bool:
        """Whether a usable FFmpeg binary is present."""
        return self._ffmpeg_locator.locate().available

    # -- Preview / resolve --------------------------------------------------
    def preview(self, url: str) -> MediaPreview:
        """Resolve ``url`` into a :class:`MediaPreview` (YouTube or Spotify)."""
        source_type = classify_url(url)
        if source_type is SourceType.UNKNOWN:
            raise CovilError(
                "Unsupported URL.",
                user_message="That link isn't a supported YouTube or Spotify URL.",
            )
        if source_type.is_spotify:
            return self._spotify().preview(url)
        return self._extractor.preview(url)

    # -- Search -------------------------------------------------------------
    def search(self, query: str, *, limit: int = 20) -> list[SearchResult]:
        """Search YouTube and return results."""
        return self._search.search(query, limit=limit)

    # -- Tasks / downloads --------------------------------------------------
    def build_request(
        self,
        preview: MediaPreview,
        *,
        audio_format: AudioFormat | None = None,
        quality_kbps: int | None = None,
        destination_dir: str | None = None,
    ) -> DownloadRequest:
        """Create a :class:`DownloadRequest` from a preview and current settings."""
        settings = self.settings
        return DownloadRequest(
            preview=preview,
            audio_format=audio_format or settings.audio_format,
            quality_kbps=quality_kbps or settings.audio_quality_kbps,
            destination_dir=destination_dir or settings.download_directory,
            embed_metadata=settings.embed_metadata,
            embed_thumbnail=settings.embed_thumbnail,
        )

    def create_tasks(self, request: DownloadRequest) -> list[DownloadTask]:
        """Expand a request into one :class:`DownloadTask` per track."""
        settings = self.settings
        collection = (
            request.collection_name
            if settings.create_collection_subfolders
            else None
        )
        total = request.preview.track_count
        tasks: list[DownloadTask] = []
        for index, track in enumerate(request.preview.tracks, start=1):
            tasks.append(
                DownloadTask(
                    track=track,
                    audio_format=request.audio_format,
                    quality_kbps=request.quality_kbps,
                    destination_dir=request.destination_dir,
                    collection_name=collection,
                    embed_metadata=request.embed_metadata,
                    embed_thumbnail=request.embed_thumbnail,
                    index=index,
                    total=total,
                )
            )
        return tasks

    def enqueue(self, request: DownloadRequest) -> list[DownloadTask]:
        """Build and enqueue tasks for a request; returns the created tasks."""
        tasks = self.create_tasks(request)
        self._queue.add(tasks)
        _log.info("Enqueued %d task(s) for %s", len(tasks), request.preview.title)
        return tasks

    def download_url(
        self, url: str, *, audio_format: AudioFormat | None = None
    ) -> list[DownloadTask]:
        """Convenience: preview a URL and enqueue everything it contains."""
        preview = self.preview(url)
        request = self.build_request(preview, audio_format=audio_format)
        return self.enqueue(request)

    def enqueue_track(
        self, track: TrackInfo, *, audio_format: AudioFormat | None = None
    ) -> list[DownloadTask]:
        """Wrap a single track in a one-item preview and enqueue it."""
        preview = MediaPreview(
            source_type=track.source_type,
            title=track.title,
            source_url=track.source_url or "",
            author=track.primary_artist,
            thumbnail_url=track.thumbnail_url,
            tracks=[track],
            total_duration_seconds=track.duration_seconds,
        )
        request = self.build_request(preview, audio_format=audio_format)
        return self.enqueue(request)

    # -- History ------------------------------------------------------------
    def recent_history(self, limit: int = 200) -> list[HistoryEntry]:
        return self._history.list_recent(limit=limit)

    def search_history(self, term: str) -> list[HistoryEntry]:
        return self._history.search(term)

    def clear_history(self) -> None:
        self._history.clear()

    # -- Library ------------------------------------------------------------
    def scan_library(self) -> list:
        return self._library.scan(self.settings.download_directory)

    # -- Favorites ----------------------------------------------------------
    def list_favorites(self) -> list[FavoriteEntry]:
        return self._favorites.list_all()

    def favorite_keys(self) -> set[tuple[str, str]]:
        """Set of ``(title, artist)`` pairs currently favourited (for rendering)."""
        return self._favorites.keys()

    def is_favorite(self, title: str, artist: str) -> bool:
        return self._favorites.is_favorite(title, artist)

    def toggle_favorite(
        self,
        title: str,
        artist: str,
        *,
        source_url: str | None = None,
        file_path: str | None = None,
    ) -> bool:
        """Add or remove a favourite. Returns whether it is now favourited."""
        if self._favorites.is_favorite(title, artist):
            self._favorites.remove_by_key(title, artist)
            return False
        self._favorites.add(
            FavoriteEntry(
                title=title, artist=artist, source_url=source_url, file_path=file_path
            )
        )
        return True

    def remove_favorite(self, favorite_id: int) -> None:
        self._favorites.remove(favorite_id)

    # -- Updates ------------------------------------------------------------
    def check_for_updates(self) -> UpdateInfo | None:
        """Return info about a newer release, or ``None`` if up to date."""
        return self._updater.check_latest()

    # -- Preferences --------------------------------------------------------
    def remember_download_directory(self, directory: str) -> None:
        """Persist ``directory`` as the default download folder."""
        if directory and directory != self.settings.download_directory:
            self._settings_manager.update(download_directory=directory)

    def remember_audio_format(self, audio_format: AudioFormat) -> None:
        """Persist ``audio_format`` as the default output format."""
        if audio_format is not self.settings.audio_format:
            self._settings_manager.update(audio_format=audio_format)

    # -- Spotify ------------------------------------------------------------
    def spotify_configured(self) -> bool:
        return self.settings.spotify_configured

    def verify_spotify(self) -> bool:
        try:
            return self._build_spotify_client().verify()
        except CovilError:
            return False

    def _spotify(self) -> SpotifyResolver:
        if self._spotify_resolver is None:
            client = self._build_spotify_client()
            self._spotify_resolver = SpotifyResolver(client)
        return self._spotify_resolver

    def _build_spotify_client(self) -> SpotifyClient:
        settings = self.settings
        if not settings.spotify_configured:
            raise SpotifyAuthError("Spotify credentials are not configured.")
        return SpotifyClient(
            settings.spotify_client_id, settings.spotify_client_secret
        )

    # -- Lifecycle ----------------------------------------------------------
    def subscribe_queue(self, observer: DownloadObserver) -> None:
        """Let the UI observe queue events (it must marshal onto its thread)."""
        self._queue.subscribe(observer)

    def shutdown(self) -> None:
        """Stop the download queue and release resources."""
        self._queue.shutdown(wait=False)

    # -- Internal handlers --------------------------------------------------
    def _on_queue_event(self, event: QueueEvent) -> None:
        if event.kind is QueueEventKind.FINISHED and event.result:
            self._record_history(event.task, event.result)

    def _record_history(self, task: DownloadTask, result: DownloadResult) -> None:
        if not result.success or not result.output_path:
            return
        try:
            entry = HistoryEntry(
                title=task.track.title,
                artist=task.track.primary_artist,
                source="Spotify" if task.track.source_type.is_spotify else "YouTube",
                source_type=task.track.source_type,
                audio_format=task.audio_format,
                file_path=result.output_path,
                source_url=task.track.source_url,
                file_size_bytes=_file_size(result.output_path),
                duration_seconds=task.track.duration_seconds,
            )
            self._history.add(entry)
        except Exception:  # noqa: BLE001 - history must never break a download
            _log.exception("Failed to record history for %s", task.label)

    def _on_settings_changed(self, settings: Settings) -> None:
        # Re-locate FFmpeg if the configured path changed and apply concurrency.
        self._ffmpeg_locator = FFmpegLocator(settings.ffmpeg_path)
        info = self._ffmpeg_locator.locate(force=True)
        self._downloader = YouTubeDownloader(info)
        self._queue.set_downloader(self._downloader)
        self._queue.set_max_workers(settings.max_concurrent_downloads)


def _file_size(path: str) -> int | None:
    try:
        return os.path.getsize(path)
    except OSError:
        return None
