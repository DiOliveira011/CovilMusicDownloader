"""Favorites view: your starred tracks, with play and remove."""

from __future__ import annotations

from pathlib import Path

import customtkinter as ctk

from covil.core.models import FavoriteEntry
from covil.gui.theme import CORNER_RADIUS, PADDING, Fonts, Palette
from covil.gui.views.base_view import BaseView
from covil.utils.formatting import truncate


class FavoritesView(BaseView):
    """Lists favourited tracks and lets the user play or unfavourite them."""

    key = "favorites"
    title = "Favorites"
    subtitle = "Your starred tracks."

    def build(self) -> None:
        self.make_header()
        self._body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))
        self._empty = ctk.CTkLabel(
            self._body,
            text="⭐  No favorites yet. Tap the star on a track to add one.",
            font=Fonts.BODY,
            text_color=Palette.TEXT_FAINT,
        )
        self._empty.pack(pady=60)

    def on_show(self) -> None:
        self._reload()

    # -- Data ---------------------------------------------------------------
    def _reload(self) -> None:
        self.context.runner.run(
            self.context.controller.list_favorites,
            on_success=self._render,
            on_error=lambda _e: None,
        )

    def _render(self, favorites: list[FavoriteEntry]) -> None:
        for child in self._body.winfo_children():
            if child is not self._empty:
                child.destroy()
        if not favorites:
            self._empty.pack(pady=60)
            return
        self._empty.pack_forget()
        for entry in favorites:
            self._build_row(entry)

    def _build_row(self, entry: FavoriteEntry) -> None:
        row = ctk.CTkFrame(self._body, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        row.pack(fill="x", pady=5)
        row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            row,
            text="⭐  " + truncate(entry.display_title, 60),
            font=Fonts.BODY_BOLD,
            text_color=Palette.TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=14)

        playable = bool(entry.file_path and Path(entry.file_path).exists())
        play_btn = ctk.CTkButton(
            row, text="▶  Play", width=92, height=30, corner_radius=8,
            font=Fonts.CAPTION,
            command=lambda: self.context.play(entry.file_path or "", entry.display_title),
        )
        if not playable:
            play_btn.configure(state="disabled")
        play_btn.grid(row=0, column=1, padx=(0, 8))

        ctk.CTkButton(
            row, text="Remove", width=88, height=30, corner_radius=8,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.ERROR,
            text_color=Palette.TEXT, font=Fonts.CAPTION,
            command=lambda: self._remove(entry),
        ).grid(row=0, column=2, padx=(0, 16))

    def _remove(self, entry: FavoriteEntry) -> None:
        if entry.id is not None:
            self.context.controller.remove_favorite(entry.id)
        self._reload()
        self.notify("Removed from favorites.", "info")
