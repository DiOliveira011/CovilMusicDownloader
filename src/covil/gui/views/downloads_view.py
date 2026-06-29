"""Downloads view: the live queue with per-item and bulk controls."""

from __future__ import annotations

import customtkinter as ctk

from covil.core.enums import DownloadStatus
from covil.core.models import DownloadTask
from covil.gui.components.download_item import DownloadItem
from covil.gui.theme import CORNER_RADIUS, PADDING, Fonts, Palette
from covil.gui.views.base_view import BaseView
from covil.services.queue.manager import QueueEvent, QueueEventKind


class DownloadsView(BaseView):
    """Shows the download queue and reacts to queue events in real time."""

    key = "downloads"
    title = "Downloads"
    subtitle = "Manage your active and completed downloads."

    def build(self) -> None:
        self.make_header()
        self._items: dict[str, DownloadItem] = {}

        self._toolbar = self._build_toolbar()
        self._body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))

        self._empty = ctk.CTkLabel(
            self._body,
            text="📭  Your download queue is empty.",
            font=Fonts.BODY,
            text_color=Palette.TEXT_FAINT,
        )
        self._empty.pack(pady=60)

        self.context.controller.subscribe_queue(self._on_queue_event)
        self._sync()

    def _build_toolbar(self) -> ctk.CTkFrame:
        bar = ctk.CTkFrame(self, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        bar.pack(fill="x", padx=PADDING * 2, pady=(0, PADDING))

        self._summary = ctk.CTkLabel(
            bar, text="", font=Fonts.SMALL, text_color=Palette.TEXT_MUTED
        )
        self._summary.pack(side="left", padx=16, pady=12)

        actions = (
            ("Pause all", self.context.controller.queue.pause_all),
            ("Resume all", self.context.controller.queue.resume_all),
            ("Clear done", self.context.controller.queue.clear_finished),
            ("Cancel all", self.context.controller.queue.cancel_all),
        )
        for text, command in reversed(actions):
            ctk.CTkButton(
                bar,
                text=text,
                width=92,
                height=30,
                corner_radius=8,
                fg_color=Palette.SURFACE_ALT,
                hover_color=Palette.SURFACE_HOVER,
                text_color=Palette.TEXT,
                font=Fonts.CAPTION,
                command=command,
            ).pack(side="right", padx=(0, 8), pady=12)
        return bar

    def on_show(self) -> None:
        self._sync()

    # -- Queue events -------------------------------------------------------
    def _on_queue_event(self, event: QueueEvent) -> None:
        # Called on a worker thread → marshal onto the UI thread.
        self.context.runner.post(lambda: self._apply_event(event))

    def _apply_event(self, event: QueueEvent) -> None:
        if event.kind is QueueEventKind.REMOVED:
            self._remove_item(event.task.id)
        else:
            self._upsert_item(event.task)
        self._refresh_summary()

    # -- Item management ----------------------------------------------------
    def _sync(self) -> None:
        tasks = self.context.controller.queue.tasks()
        present = {task.id for task in tasks}
        for task in tasks:
            self._upsert_item(task)
        for task_id in list(self._items):
            if task_id not in present:
                self._remove_item(task_id)
        self._refresh_summary()

    def _upsert_item(self, task: DownloadTask) -> None:
        self._empty.pack_forget()
        item = self._items.get(task.id)
        if item is None:
            item = DownloadItem(
                self._body,
                task,
                on_pause=self.context.controller.queue.pause,
                on_resume=self.context.controller.queue.resume,
                on_cancel=self.context.controller.queue.cancel,
            )
            item.pack(fill="x", pady=6)
            self._items[task.id] = item
        else:
            item.update_from(task)

    def _remove_item(self, task_id: str) -> None:
        item = self._items.pop(task_id, None)
        if item is not None:
            item.destroy()
        if not self._items:
            self._empty.pack(pady=60)

    def _refresh_summary(self) -> None:
        tasks = self.context.controller.queue.tasks()
        active = sum(1 for t in tasks if t.status is DownloadStatus.RUNNING)
        queued = sum(1 for t in tasks if t.status is DownloadStatus.QUEUED)
        paused = sum(1 for t in tasks if t.status is DownloadStatus.PAUSED)
        done = sum(1 for t in tasks if t.status is DownloadStatus.COMPLETED)
        failed = sum(1 for t in tasks if t.status is DownloadStatus.FAILED)
        self._summary.configure(
            text=(
                f"{active} downloading   •   {queued} queued   •   "
                f"{paused} paused   •   {done} done   •   {failed} failed"
            )
        )
