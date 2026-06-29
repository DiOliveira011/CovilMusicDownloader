"""Tests for the download queue manager using a fake downloader."""

from __future__ import annotations

import threading
import time

from covil.core.enums import AudioFormat, DownloadStatus
from covil.core.models import (
    DownloadProgress,
    DownloadResult,
    DownloadTask,
    TrackInfo,
)
from covil.services.queue.manager import (
    DownloadQueueManager,
    QueueEvent,
    QueueEventKind,
)


class FakeDownloader:
    """A downloader stand-in that simulates progress without any I/O."""

    def __init__(self) -> None:
        self.started = threading.Event()

    def download(self, task, *, progress_callback=None, cancel_event=None, pause_event=None):
        self.started.set()
        if progress_callback:
            progress_callback(
                DownloadProgress(
                    status=DownloadStatus.RUNNING,
                    downloaded_bytes=50,
                    total_bytes=100,
                )
            )
        # Title "fail" -> failure, "block" -> wait for cancel, else success.
        if task.track.title == "fail":
            return DownloadResult(task.id, task.label, success=False, error="boom")
        if task.track.title == "block":
            while not (cancel_event and cancel_event.is_set()):
                time.sleep(0.01)
            return DownloadResult(task.id, task.label, success=False, error="Cancelled")
        return DownloadResult(
            task.id, task.label, success=True, output_path="/x/out.mp3"
        )


def _task(title: str) -> DownloadTask:
    return DownloadTask(
        track=TrackInfo(title=title, artists=["A"], source_url="http://x"),
        audio_format=AudioFormat.MP3,
        quality_kbps=320,
        destination_dir="/tmp",
    )


def _wait_for(predicate, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.02)
    return False


def test_successful_downloads_complete() -> None:
    manager = DownloadQueueManager(FakeDownloader(), max_workers=2)
    finished: list[QueueEvent] = []
    manager.subscribe(
        lambda e: finished.append(e) if e.kind is QueueEventKind.FINISHED else None
    )

    tasks = [_task("a"), _task("b"), _task("c")]
    manager.add(tasks)

    assert _wait_for(lambda: len(finished) == 3)
    assert all(t.status is DownloadStatus.COMPLETED for t in manager.tasks())
    manager.shutdown()


def test_failed_download_marked_failed() -> None:
    manager = DownloadQueueManager(FakeDownloader(), max_workers=1)
    done = threading.Event()
    manager.subscribe(
        lambda e: done.set() if e.kind is QueueEventKind.FINISHED else None
    )
    manager.add([_task("fail")])
    assert done.wait(timeout=5)
    assert manager.tasks()[0].status is DownloadStatus.FAILED
    assert manager.tasks()[0].error == "boom"
    manager.shutdown()


def test_cancel_running_task() -> None:
    downloader = FakeDownloader()
    manager = DownloadQueueManager(downloader, max_workers=1)
    task = _task("block")
    manager.add([task])

    assert downloader.started.wait(timeout=5)
    manager.cancel(task.id)

    assert _wait_for(lambda: manager.tasks()[0].status is DownloadStatus.CANCELLED)
    manager.shutdown()


def test_clear_finished_removes_terminal_tasks() -> None:
    manager = DownloadQueueManager(FakeDownloader(), max_workers=2)
    finished: list[QueueEvent] = []
    manager.subscribe(
        lambda e: finished.append(e) if e.kind is QueueEventKind.FINISHED else None
    )
    manager.add([_task("a"), _task("b")])
    assert _wait_for(lambda: len(finished) == 2)
    manager.clear_finished()
    assert manager.tasks() == []
    manager.shutdown()
