"""Download options row: destination folder + output format selector."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from covil.core.enums import AudioFormat
from covil.gui.theme import CORNER_RADIUS, Fonts, Palette
from covil.utils.formatting import truncate

_FORMAT_LABELS = {
    "MP3": AudioFormat.MP3,
    "FLAC": AudioFormat.FLAC,
    "WAV": AudioFormat.WAV,
    "MP4": AudioFormat.MP4,
}
_LABEL_BY_FORMAT = {fmt: label for label, fmt in _FORMAT_LABELS.items()}


class OptionsBar(ctk.CTkFrame):
    """Lets the user choose the destination folder and audio format."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        initial_dir: str,
        initial_format: AudioFormat,
        on_change: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(master, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        self._destination = initial_dir
        self._on_change = on_change

        self.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self, text="Folder", font=Fonts.SMALL, text_color=Palette.TEXT_MUTED
        ).grid(row=0, column=0, padx=(16, 10), pady=14, sticky="w")

        self._folder_label = ctk.CTkLabel(
            self,
            text=self._short_path(initial_dir),
            font=Fonts.BODY,
            text_color=Palette.TEXT,
            anchor="w",
        )
        self._folder_label.grid(row=0, column=1, sticky="ew", pady=14)

        ctk.CTkButton(
            self,
            text="Browse",
            width=92,
            height=34,
            corner_radius=8,
            fg_color=Palette.SURFACE_ALT,
            hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT,
            font=Fonts.SMALL,
            command=self._choose_folder,
        ).grid(row=0, column=2, padx=10, pady=14)

        ctk.CTkLabel(
            self, text="Format", font=Fonts.SMALL, text_color=Palette.TEXT_MUTED
        ).grid(row=0, column=3, padx=(10, 8), pady=14)

        self._format = ctk.CTkSegmentedButton(
            self,
            values=list(_FORMAT_LABELS.keys()),
            font=Fonts.SMALL,
            command=lambda _v: self._notify(),
        )
        self._format.set(_LABEL_BY_FORMAT.get(initial_format, "MP3"))
        self._format.grid(row=0, column=4, padx=(0, 16), pady=14)

    # -- API ----------------------------------------------------------------
    def destination(self) -> str:
        return self._destination

    def audio_format(self) -> AudioFormat:
        return _FORMAT_LABELS.get(self._format.get(), AudioFormat.MP3)

    # -- Internals ----------------------------------------------------------
    def _choose_folder(self) -> None:
        selected = filedialog.askdirectory(
            initialdir=self._destination, title="Choose download folder"
        )
        if selected:
            self._destination = selected
            self._folder_label.configure(text=self._short_path(selected))
            self._notify()

    def _notify(self) -> None:
        if self._on_change:
            self._on_change()

    @staticmethod
    def _short_path(path: str) -> str:
        try:
            home = str(Path.home())
            display = path.replace(home, "~")
        except Exception:  # noqa: BLE001
            display = path
        return truncate(display, 54)
