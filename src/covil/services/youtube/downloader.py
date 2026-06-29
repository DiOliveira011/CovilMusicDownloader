"""The YouTube download worker.

Downloads a single :class:`DownloadTask`'s audio with yt-dlp, converts it to the
requested format via FFmpeg, then writes metadata and cover art. Supports
cooperative pause and cancellation through ``threading.Event`` objects so it
integrates cleanly with the queue manager and never blocks the UI thread.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from threading import Event
from typing import Any

from covil.core.enums import AudioFormat, DownloadStatus
from covil.core.exceptions import FFmpegNotFoundError
from covil.core.models import DownloadProgress, DownloadResult, DownloadTask
from covil.services.ffmpeg.locator import FFmpegInfo
from covil.services.metadata.artwork import fetch_artwork
from covil.services.metadata.tagger import MetadataTagger
from covil.services.organizer import ensure_unique, plan_output_path
from covil.services.youtube.common import base_ydl_options, translate_error
from covil.utils.logger import get_logger

_log = get_logger("services.youtube.downloader")

ProgressCallback = Callable[[DownloadProgress], None]


class _DownloadCancelledError(Exception):
    """Internal signal used to abort yt-dlp from within a progress hook."""


class YouTubeDownloader:
    """Downloads one track at a time; safe to use from worker threads."""

    def __init__(
        self,
        ffmpeg: FFmpegInfo,
        tagger: MetadataTagger | None = None,
    ) -> None:
        self._ffmpeg = ffmpeg
        self._tagger = tagger or MetadataTagger()

    def download(
        self,
        task: DownloadTask,
        *,
        progress_callback: ProgressCallback | None = None,
        cancel_event: Event | None = None,
        pause_event: Event | None = None,
    ) -> DownloadResult:
        """Download and convert ``task``, returning a :class:`DownloadResult`.

        This method does not raise for expected failures; it captures them in the
        returned result so the queue can continue with the next task.
        """
        started = time.monotonic()
        if not self._ffmpeg.available:
            raise FFmpegNotFoundError()

        if not task.track.source_url:
            return self._failure(task, "This track has no source URL to download.")

        target = ensure_unique(plan_output_path(task))
        target.parent.mkdir(parents=True, exist_ok=True)

        try:
            self._run_download(task, target, progress_callback, cancel_event, pause_event)
        except _DownloadCancelledError:
            self._cleanup_partial(target)
            return DownloadResult(
                task_id=task.id,
                title=task.label,
                success=False,
                error="Cancelled",
            )
        except Exception as exc:  # noqa: BLE001 - translated to a friendly error
            error = translate_error(exc)
            _log.warning("Download failed for %s: %s", task.label, error)
            self._cleanup_partial(target)
            return self._failure(task, error.user_message)

        if not target.exists():
            return self._failure(task, "The downloaded file could not be found.")

        self._apply_metadata(task, target)

        task.output_path = str(target)
        elapsed = time.monotonic() - started
        _log.info("Downloaded %s -> %s (%.1fs)", task.label, target.name, elapsed)
        return DownloadResult(
            task_id=task.id,
            title=task.label,
            success=True,
            output_path=str(target),
            elapsed_seconds=elapsed,
        )

    # -- yt-dlp orchestration ----------------------------------------------
    def _run_download(
        self,
        task: DownloadTask,
        target: Path,
        progress_callback: ProgressCallback | None,
        cancel_event: Event | None,
        pause_event: Event | None,
    ) -> None:
        from yt_dlp import YoutubeDL

        output_template = str(target.with_suffix("")) + ".%(ext)s"
        hook = self._make_progress_hook(
            progress_callback, cancel_event, pause_event
        )
        options = self._build_options(task, output_template, hook)

        with YoutubeDL(options) as ydl:
            ydl.download([task.track.source_url])  # type: ignore[list-item]

    def _build_options(
        self,
        task: DownloadTask,
        output_template: str,
        hook: Callable[[dict[str, Any]], None],
    ) -> dict[str, Any]:
        options = base_ydl_options()
        options.update(
            {
                "outtmpl": output_template,
                "ffmpeg_location": self._ffmpeg.location_dir,
                "progress_hooks": [hook],
                "noplaylist": True,
                "overwrites": True,
            }
        )
        if task.audio_format.is_video:
            options.update(self._video_options())
        else:
            options.update(self._audio_options(task))
        return options

    @staticmethod
    def _audio_options(task: DownloadTask) -> dict[str, Any]:
        """yt-dlp options to extract audio in the requested format."""
        quality = (
            str(task.quality_kbps) if task.audio_format.supports_quality else "0"
        )
        return {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": task.audio_format.value,
                    "preferredquality": quality,
                }
            ],
        }

    @staticmethod
    def _video_options() -> dict[str, Any]:
        """yt-dlp options to download video + audio and merge into MP4 (<=1080p)."""
        return {
            "format": (
                "bestvideo[height<=1080]+bestaudio/"
                "best[height<=1080]/best"
            ),
            "merge_output_format": "mp4",
            "postprocessors": [
                {"key": "FFmpegVideoRemuxer", "preferedformat": "mp4"}
            ],
        }

    def _make_progress_hook(
        self,
        progress_callback: ProgressCallback | None,
        cancel_event: Event | None,
        pause_event: Event | None,
    ) -> Callable[[dict[str, Any]], None]:
        def hook(payload: dict[str, Any]) -> None:
            self._honour_pause(pause_event, cancel_event)
            if cancel_event is not None and cancel_event.is_set():
                raise _DownloadCancelledError()

            if progress_callback is None:
                return

            status = payload.get("status")
            if status == "downloading":
                progress_callback(
                    DownloadProgress(
                        status=DownloadStatus.RUNNING,
                        downloaded_bytes=int(payload.get("downloaded_bytes") or 0),
                        total_bytes=_total_bytes(payload),
                        speed_bps=_as_float(payload.get("speed")),
                        eta_seconds=_as_float(payload.get("eta")),
                        filename=_basename(payload.get("filename")),
                    )
                )
            elif status == "finished":
                # Raw download done; FFmpeg conversion is about to run.
                total = _total_bytes(payload)
                progress_callback(
                    DownloadProgress(
                        status=DownloadStatus.RUNNING,
                        downloaded_bytes=total or 0,
                        total_bytes=total,
                        filename=_basename(payload.get("filename")),
                    )
                )

        return hook

    @staticmethod
    def _honour_pause(pause_event: Event | None, cancel_event: Event | None) -> None:
        """Block while paused, polling for cancellation."""
        if pause_event is None:
            return
        while pause_event.is_set():
            if cancel_event is not None and cancel_event.is_set():
                raise _DownloadCancelledError()
            time.sleep(0.2)

    # -- Post-processing ----------------------------------------------------
    def _apply_metadata(self, task: DownloadTask, target: Path) -> None:
        if not task.embed_metadata and not task.embed_thumbnail:
            return
        cover_bytes = None
        if task.embed_thumbnail and task.track.thumbnail_url:
            cover_bytes = fetch_artwork(task.track.thumbnail_url)
        try:
            self._tagger.tag(
                target,
                task.track,
                task.audio_format,
                cover_bytes=cover_bytes if task.embed_thumbnail else None,
            )
        except Exception as exc:  # noqa: BLE001 - tagging is best-effort
            _log.debug("Metadata tagging skipped for %s: %s", target.name, exc)

    @staticmethod
    def _cleanup_partial(target: Path) -> None:
        """Remove leftover partial/converted files after a failure/cancel."""
        try:
            for sibling in target.parent.glob(target.stem + ".*"):
                if sibling.suffix in {".part", ".ytdl", ".webm", ".m4a"} or sibling == target:
                    sibling.unlink(missing_ok=True)
        except OSError:
            pass

    @staticmethod
    def _failure(task: DownloadTask, message: str) -> DownloadResult:
        return DownloadResult(
            task_id=task.id,
            title=task.label,
            success=False,
            error=message,
        )


# --- helpers ---------------------------------------------------------------
def _total_bytes(payload: dict[str, Any]) -> int | None:
    total = payload.get("total_bytes") or payload.get("total_bytes_estimate")
    return int(total) if total else None


def _as_float(value: Any) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _basename(path: Any) -> str | None:
    if not path:
        return None
    return Path(str(path)).name


# Backwards/explicit re-export of the audio format enum for callers.
__all__ = ["YouTubeDownloader", "AudioFormat"]
