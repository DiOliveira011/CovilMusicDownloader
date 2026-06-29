"""Concurrent download queue built on ThreadPoolExecutor."""

from __future__ import annotations

from covil.services.queue.manager import (
    DownloadObserver,
    DownloadQueueManager,
    QueueEvent,
    QueueEventKind,
)

__all__ = [
    "DownloadObserver",
    "DownloadQueueManager",
    "QueueEvent",
    "QueueEventKind",
]
