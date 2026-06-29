"""A single YouTube search result row with a download action."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from covil.core.models import SearchResult
from covil.gui.components.image_loader import ImageLoader
from covil.gui.theme import CORNER_RADIUS, Fonts, Palette
from covil.utils.formatting import format_duration, truncate

_THUMB_SIZE = (96, 54)


class ResultItem(ctk.CTkFrame):
    """Displays a search hit (thumbnail, title, channel) and a Download button."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        result: SearchResult,
        *,
        images: ImageLoader,
        on_download: Callable[[SearchResult], None],
    ) -> None:
        super().__init__(master, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        self._result = result
        self.grid_columnconfigure(1, weight=1)

        self._thumb = ctk.CTkLabel(
            self,
            text="▶",
            width=_THUMB_SIZE[0],
            height=_THUMB_SIZE[1],
            corner_radius=6,
            fg_color=Palette.SURFACE_ALT,
            text_color=Palette.TEXT_FAINT,
        )
        self._thumb.grid(row=0, column=0, rowspan=2, padx=12, pady=12)
        if result.thumbnail_url:
            images.load(result.thumbnail_url, _THUMB_SIZE, self._set_thumb)

        ctk.CTkLabel(
            self,
            text=truncate(result.title, 60),
            font=Fonts.BODY_BOLD,
            text_color=Palette.TEXT,
            anchor="w",
        ).grid(row=0, column=1, sticky="ew", pady=(12, 0))

        meta = result.uploader or "Unknown channel"
        if result.duration_seconds:
            meta += f"   •   {format_duration(result.duration_seconds)}"
        ctk.CTkLabel(
            self, text=meta, font=Fonts.CAPTION, text_color=Palette.TEXT_MUTED, anchor="w"
        ).grid(row=1, column=1, sticky="ew", pady=(0, 12))

        ctk.CTkButton(
            self,
            text="⬇  Download",
            width=120,
            height=34,
            corner_radius=8,
            font=Fonts.SMALL,
            command=lambda: on_download(result),
        ).grid(row=0, column=2, rowspan=2, padx=12)

    def _set_thumb(self, image: ctk.CTkImage) -> None:
        self._thumb.configure(image=image, text="")
