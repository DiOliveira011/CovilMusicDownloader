"""A single row in the Downloads queue, with live progress and controls."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from covil.core.enums import DownloadStatus
from covil.core.models import DownloadTask
from covil.gui.theme import CORNER_RADIUS, Fonts, Palette
from covil.utils.formatting import (
    format_bytes,
    format_duration,
    format_percent,
    format_speed,
    truncate,
)

_STATUS_COLORS = {
    DownloadStatus.QUEUED: Palette.TEXT_FAINT,
    DownloadStatus.RUNNING: Palette.ACCENT,
    DownloadStatus.PAUSED: Palette.WARNING,
    DownloadStatus.COMPLETED: Palette.SUCCESS,
    DownloadStatus.FAILED: Palette.ERROR,
    DownloadStatus.CANCELLED: Palette.TEXT_FAINT,
    DownloadStatus.SKIPPED: Palette.TEXT_FAINT,
}


class DownloadItem(ctk.CTkFrame):
    """Displays a download task and exposes pause/resume/cancel actions."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        task: DownloadTask,
        *,
        on_pause: Callable[[str], None],
        on_resume: Callable[[str], None],
        on_cancel: Callable[[str], None],
    ) -> None:
        super().__init__(master, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        self._task = task
        self._on_pause = on_pause
        self._on_resume = on_resume
        self._on_cancel = on_cancel

        self.grid_columnconfigure(0, weight=1)

        self._title = ctk.CTkLabel(
            self,
            text=truncate(task.label, 64),
            font=Fonts.BODY_BOLD,
            text_color=Palette.TEXT,
            anchor="w",
        )
        self._title.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))

        self._status = ctk.CTkLabel(
            self, text="Queued", font=Fonts.CAPTION, text_color=Palette.TEXT_FAINT
        )
        self._status.grid(row=0, column=1, sticky="e", padx=16, pady=(12, 0))

        self._progress = ctk.CTkProgressBar(self, height=8, corner_radius=4)
        self._progress.set(0)
        self._progress.grid(row=1, column=0, columnspan=2, sticky="ew", padx=16, pady=8)

        self._detail = ctk.CTkLabel(
            self, text="", font=Fonts.CAPTION, text_color=Palette.TEXT_MUTED, anchor="w"
        )
        self._detail.grid(row=2, column=0, sticky="ew", padx=16, pady=(0, 12))

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=2, column=1, sticky="e", padx=16, pady=(0, 12))
        self._toggle_btn = ctk.CTkButton(
            controls,
            text="Pause",
            width=72,
            height=28,
            corner_radius=8,
            fg_color=Palette.SURFACE_ALT,
            hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT,
            font=Fonts.CAPTION,
            command=self._toggle,
        )
        self._toggle_btn.pack(side="left", padx=(0, 8))
        self._cancel_btn = ctk.CTkButton(
            controls,
            text="Cancel",
            width=72,
            height=28,
            corner_radius=8,
            fg_color=Palette.SURFACE_ALT,
            hover_color=Palette.ERROR,
            text_color=Palette.TEXT,
            font=Fonts.CAPTION,
            command=lambda: self._on_cancel(self._task.id),
        )
        self._cancel_btn.pack(side="left")

        self.update_from(task)

    # -- API ----------------------------------------------------------------
    def update_from(self, task: DownloadTask) -> None:
        """Refresh the row from the latest ``task`` state."""
        self._task = task
        status = task.status
        self._progress.set(task.progress.percent)
        self._progress.configure(
            progress_color=_STATUS_COLORS.get(status, Palette.PRIMARY)
        )
        self._status.configure(
            text=status.value.capitalize(),
            text_color=_STATUS_COLORS.get(status, Palette.TEXT_FAINT),
        )
        self._detail.configure(text=self._detail_text(task))
        self._refresh_controls(status)

    # -- Internals ----------------------------------------------------------
    def _detail_text(self, task: DownloadTask) -> str:
        status = task.status
        progress = task.progress
        if status is DownloadStatus.RUNNING:
            bits = [format_percent(progress.percent)]
            if progress.speed_bps:
                bits.append(format_speed(progress.speed_bps))
            if progress.eta_seconds is not None:
                bits.append(format_duration(progress.eta_seconds) + " left")
            return "   •   ".join(bits)
        if status is DownloadStatus.PAUSED:
            return f"Paused at {format_percent(progress.percent)}"
        if status is DownloadStatus.COMPLETED:
            size = format_bytes(progress.total_bytes) if progress.total_bytes else ""
            return f"Completed{('   •   ' + size) if size else ''}"
        if status is DownloadStatus.FAILED:
            return truncate(task.error or "Failed", 70)
        if status is DownloadStatus.CANCELLED:
            return "Cancelled"
        return "Waiting in queue…"

    def _refresh_controls(self, status: DownloadStatus) -> None:
        if status.is_terminal:
            self._toggle_btn.configure(state="disabled", text="Pause")
            self._cancel_btn.configure(state="disabled")
            return
        self._cancel_btn.configure(state="normal")
        if status is DownloadStatus.PAUSED:
            self._toggle_btn.configure(state="normal", text="Resume")
        else:
            self._toggle_btn.configure(state="normal", text="Pause")

    def _toggle(self) -> None:
        if self._task.status is DownloadStatus.PAUSED:
            self._on_resume(self._task.id)
        else:
            self._on_pause(self._task.id)
