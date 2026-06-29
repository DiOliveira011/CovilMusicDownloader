"""Thread-pool backed download queue.

The manager owns the worker pool, per-task pause/cancel signals and broadcasts
state changes to observers. It is intentionally ignorant of the UI and the
database: observers (e.g. a UI controller) decide what to do with events such as
recording history. All callbacks fire on worker threads — observers are
responsible for marshalling onto their own thread (the GUI uses ``after``).
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import Enum

from covil.core.enums import DownloadStatus
from covil.core.models import DownloadProgress, DownloadResult, DownloadTask
from covil.services.youtube.downloader import YouTubeDownloader
from covil.utils.logger import get_logger

_log = get_logger("services.queue")


class QueueEventKind(str, Enum):
    """Kinds of queue events emitted to observers."""

    ADDED = "added"
    UPDATED = "updated"
    FINISHED = "finished"
    REMOVED = "removed"


@dataclass(slots=True)
class QueueEvent:
    """A single notification about a task's lifecycle."""

    kind: QueueEventKind
    task: DownloadTask
    result: DownloadResult | None = None


DownloadObserver = Callable[[QueueEvent], None]


@dataclass(slots=True)
class _TaskSignals:
    """Per-task threading primitives and its scheduled future."""

    cancel: threading.Event = field(default_factory=threading.Event)
    pause: threading.Event = field(default_factory=threading.Event)
    future: Future[None] | None = None


class DownloadQueueManager:
    """Schedules and supervises concurrent downloads."""

    def __init__(self, downloader: YouTubeDownloader, max_workers: int = 3) -> None:
        self._downloader = downloader
        self._max_workers = max(1, max_workers)
        self._pending_max_workers: int | None = None
        self._executor = ThreadPoolExecutor(
            max_workers=self._max_workers,
            thread_name_prefix="covil-dl",
        )
        self._lock = threading.RLock()
        self._tasks: dict[str, DownloadTask] = {}
        self._signals: dict[str, _TaskSignals] = {}
        self._observers: list[DownloadObserver] = []
        self._order: list[str] = []

    # -- Observers ----------------------------------------------------------
    def subscribe(self, observer: DownloadObserver) -> None:
        """Register an observer to receive :class:`QueueEvent` notifications."""
        with self._lock:
            if observer not in self._observers:
                self._observers.append(observer)

    def unsubscribe(self, observer: DownloadObserver) -> None:
        with self._lock:
            if observer in self._observers:
                self._observers.remove(observer)

    # -- Enqueue ------------------------------------------------------------
    def add(self, tasks: list[DownloadTask]) -> None:
        """Add and schedule one or more tasks."""
        for task in tasks:
            self._add_one(task)

    def _add_one(self, task: DownloadTask) -> None:
        with self._lock:
            self._tasks[task.id] = task
            self._signals[task.id] = _TaskSignals()
            self._order.append(task.id)
            task.status = DownloadStatus.QUEUED
            future = self._executor.submit(self._execute, task.id)
            self._signals[task.id].future = future
        self._emit(QueueEvent(QueueEventKind.ADDED, task))

    # -- Controls -----------------------------------------------------------
    def pause(self, task_id: str) -> None:
        """Pause a running task (no effect on terminal tasks)."""
        with self._lock:
            task = self._tasks.get(task_id)
            signals = self._signals.get(task_id)
            if not task or not signals or task.status.is_terminal:
                return
            signals.pause.set()
            task.status = DownloadStatus.PAUSED
            task.progress.status = DownloadStatus.PAUSED
        if task:
            self._emit(QueueEvent(QueueEventKind.UPDATED, task))

    def resume(self, task_id: str) -> None:
        """Resume a paused task."""
        with self._lock:
            task = self._tasks.get(task_id)
            signals = self._signals.get(task_id)
            if not task or not signals or task.status is not DownloadStatus.PAUSED:
                return
            signals.pause.clear()
            task.status = DownloadStatus.RUNNING
            task.progress.status = DownloadStatus.RUNNING
        if task:
            self._emit(QueueEvent(QueueEventKind.UPDATED, task))

    def cancel(self, task_id: str) -> None:
        """Cancel a task, whether queued, running or paused."""
        with self._lock:
            task = self._tasks.get(task_id)
            signals = self._signals.get(task_id)
            if not task or not signals or task.status.is_terminal:
                return
            signals.cancel.set()
            signals.pause.clear()  # unblock a paused worker so it can exit
            # If still queued, try to drop it before it ever runs.
            never_started = task.status is DownloadStatus.QUEUED
            if signals.future is not None and signals.future.cancel():
                never_started = True
            if never_started:
                task.status = DownloadStatus.CANCELLED
        if task and task.status is DownloadStatus.CANCELLED:
            self._finalize(
                task,
                DownloadResult(task.id, task.label, success=False, error="Cancelled"),
            )

    def pause_all(self) -> None:
        for task_id in self._snapshot_ids():
            self.pause(task_id)

    def resume_all(self) -> None:
        for task_id in self._snapshot_ids():
            self.resume(task_id)

    def cancel_all(self) -> None:
        for task_id in self._snapshot_ids():
            self.cancel(task_id)

    def clear_finished(self) -> None:
        """Remove terminal tasks from the queue, emitting REMOVED for each."""
        removed: list[DownloadTask] = []
        with self._lock:
            for task_id in list(self._order):
                task = self._tasks.get(task_id)
                if task and task.status.is_terminal:
                    removed.append(task)
                    self._tasks.pop(task_id, None)
                    self._signals.pop(task_id, None)
                    self._order.remove(task_id)
        for task in removed:
            self._emit(QueueEvent(QueueEventKind.REMOVED, task))

    # -- Introspection ------------------------------------------------------
    def tasks(self) -> list[DownloadTask]:
        """Return a snapshot of tasks in submission order."""
        with self._lock:
            return [self._tasks[tid] for tid in self._order if tid in self._tasks]

    def active_count(self) -> int:
        """Number of tasks currently running or paused."""
        with self._lock:
            return sum(1 for t in self._tasks.values() if t.status.is_active)

    def pending_count(self) -> int:
        """Number of tasks queued or active (not yet terminal)."""
        with self._lock:
            return sum(1 for t in self._tasks.values() if not t.status.is_terminal)

    def set_downloader(self, downloader: YouTubeDownloader) -> None:
        """Swap the worker used for *future* downloads (e.g. after settings change).

        In-flight downloads keep the downloader they started with.
        """
        with self._lock:
            self._downloader = downloader

    def set_max_workers(self, max_workers: int) -> None:
        """Change concurrency; applied immediately when the queue is idle."""
        max_workers = max(1, max_workers)
        with self._lock:
            if max_workers == self._max_workers:
                return
            if self.pending_count() == 0:
                self._swap_executor(max_workers)
            else:
                self._pending_max_workers = max_workers

    # -- Worker -------------------------------------------------------------
    def _execute(self, task_id: str) -> None:
        with self._lock:
            task = self._tasks.get(task_id)
            signals = self._signals.get(task_id)
        if task is None or signals is None:
            return
        if signals.cancel.is_set():
            self._finalize(
                task,
                DownloadResult(task.id, task.label, success=False, error="Cancelled"),
            )
            return

        self._set_status(task, DownloadStatus.RUNNING)
        try:
            result = self._downloader.download(
                task,
                progress_callback=lambda p: self._on_progress(task_id, p),
                cancel_event=signals.cancel,
                pause_event=signals.pause,
            )
        except Exception as exc:  # noqa: BLE001 - keep the pool alive
            _log.exception("Unexpected download error for %s", task.label)
            result = DownloadResult(
                task.id, task.label, success=False, error=str(exc)
            )
        self._finalize(task, result)

    def _on_progress(self, task_id: str, progress: DownloadProgress) -> None:
        with self._lock:
            task = self._tasks.get(task_id)
            if task is None:
                return
            # Preserve a paused status against in-flight progress callbacks.
            if task.status is DownloadStatus.PAUSED:
                progress.status = DownloadStatus.PAUSED
            task.progress = progress
            if task.status is not DownloadStatus.PAUSED:
                task.status = DownloadStatus.RUNNING
        self._emit(QueueEvent(QueueEventKind.UPDATED, task))

    def _finalize(self, task: DownloadTask, result: DownloadResult) -> None:
        with self._lock:
            signals = self._signals.get(task.id)
            cancelled = bool(signals and signals.cancel.is_set())
            if cancelled:
                task.status = DownloadStatus.CANCELLED
            elif result.success:
                task.status = DownloadStatus.COMPLETED
                task.output_path = result.output_path
            else:
                task.status = DownloadStatus.FAILED
                task.error = result.error
            task.progress.status = task.status

            # Apply any deferred concurrency change once the queue drains.
            if self._pending_max_workers is not None and self.pending_count() == 0:
                self._swap_executor(self._pending_max_workers)
                self._pending_max_workers = None
        self._emit(QueueEvent(QueueEventKind.FINISHED, task, result))

    # -- Internals ----------------------------------------------------------
    def _set_status(self, task: DownloadTask, status: DownloadStatus) -> None:
        with self._lock:
            task.status = status
            task.progress.status = status
        self._emit(QueueEvent(QueueEventKind.UPDATED, task))

    def _swap_executor(self, max_workers: int) -> None:
        old = self._executor
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix="covil-dl"
        )
        self._max_workers = max_workers
        old.shutdown(wait=False)

    def _snapshot_ids(self) -> list[str]:
        with self._lock:
            return list(self._order)

    def _emit(self, event: QueueEvent) -> None:
        with self._lock:
            observers = list(self._observers)
        for observer in observers:
            try:
                observer(event)
            except Exception:  # noqa: BLE001 - an observer must not break the queue
                _log.exception("Queue observer raised")

    def shutdown(self, *, wait: bool = False) -> None:
        """Cancel everything and shut the worker pool down."""
        self.cancel_all()
        self._executor.shutdown(wait=wait, cancel_futures=True)
