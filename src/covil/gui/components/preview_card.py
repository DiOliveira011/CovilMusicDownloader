"""A rich preview card shown before downloading.

Displays cover art, title, author, track count, total duration and an estimated
download size for the currently selected format.
"""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from covil.core.enums import AudioFormat
from covil.core.models import MediaPreview
from covil.gui.components.image_loader import ImageLoader
from covil.gui.theme import CORNER_RADIUS, Fonts, Palette
from covil.utils.formatting import (
    format_bytes,
    format_count,
    format_duration,
    truncate,
)

_COVER_SIZE = (148, 148)


class PreviewCard(ctk.CTkFrame):
    """Shows metadata for a resolved URL and a primary Download action."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        images: ImageLoader,
        on_download: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        self._images = images
        self._on_download = on_download
        self._preview: MediaPreview | None = None
        self._audio_format = AudioFormat.MP3
        self._quality = 320

        self.grid_columnconfigure(1, weight=1)

        self._cover = ctk.CTkLabel(
            self,
            text="🎵",
            width=_COVER_SIZE[0],
            height=_COVER_SIZE[1],
            corner_radius=CORNER_RADIUS,
            fg_color=Palette.SURFACE_ALT,
            font=(Fonts.TITLE[0], 40),
            text_color=Palette.TEXT_FAINT,
        )
        self._cover.grid(row=0, column=0, rowspan=4, padx=18, pady=18, sticky="n")

        self._title = ctk.CTkLabel(
            self, text="", font=Fonts.TITLE, text_color=Palette.TEXT, anchor="w"
        )
        self._title.grid(row=0, column=1, sticky="ew", padx=(0, 18), pady=(20, 0))

        self._author = ctk.CTkLabel(
            self, text="", font=Fonts.BODY, text_color=Palette.TEXT_MUTED, anchor="w"
        )
        self._author.grid(row=1, column=1, sticky="ew", padx=(0, 18), pady=(2, 0))

        self._meta = ctk.CTkLabel(
            self, text="", font=Fonts.SMALL, text_color=Palette.TEXT_FAINT, anchor="w"
        )
        self._meta.grid(row=2, column=1, sticky="ew", padx=(0, 18), pady=(10, 0))

        self._download_btn = ctk.CTkButton(
            self,
            text="⬇  Download",
            height=42,
            corner_radius=CORNER_RADIUS,
            font=Fonts.SUBHEADING,
            command=self._on_download,
        )
        self._download_btn.grid(
            row=3, column=1, sticky="ew", padx=(0, 18), pady=(14, 20)
        )

    # -- API ----------------------------------------------------------------
    def show(
        self, preview: MediaPreview, audio_format: AudioFormat, quality: int
    ) -> None:
        """Populate the card from ``preview`` and reveal it."""
        self._preview = preview
        self._audio_format = audio_format
        self._quality = quality

        self._title.configure(text=truncate(preview.title, 70))
        self._author.configure(text=truncate(preview.author or "Unknown", 70))
        self._refresh_meta()
        self._download_btn.configure(state="normal", text="⬇  Download")

        self._cover.configure(image=None, text="🎵")
        if preview.thumbnail_url:
            self._images.load(preview.thumbnail_url, _COVER_SIZE, self._set_cover)

    def update_estimate(self, audio_format: AudioFormat, quality: int) -> None:
        """Recompute the size estimate after a format/quality change."""
        self._audio_format = audio_format
        self._quality = quality
        if self._preview is not None:
            self._refresh_meta()

    def set_downloading(self, downloading: bool) -> None:
        self._download_btn.configure(
            state="disabled" if downloading else "normal",
            text="Queued ✓" if downloading else "⬇  Download",
        )

    # -- Internals ----------------------------------------------------------
    def _refresh_meta(self) -> None:
        assert self._preview is not None
        preview = self._preview
        parts: list[str] = []
        if preview.is_collection:
            parts.append(format_count(preview.track_count, "track"))
        else:
            parts.append(preview.source_type.value.replace("_", " ").title())
        if preview.total_duration_seconds:
            parts.append(format_duration(preview.total_duration_seconds))
        size = preview.estimated_size_bytes(self._audio_format, self._quality)
        if size:
            parts.append(f"≈ {format_bytes(size)} · {self._audio_format.value.upper()}")
        self._meta.configure(text="    •    ".join(parts))

    def _set_cover(self, image: ctk.CTkImage) -> None:
        self._cover.configure(image=image, text="")
