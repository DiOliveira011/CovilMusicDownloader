"""History view: a searchable log of completed downloads (from SQLite)."""

from __future__ import annotations

import os
from pathlib import Path

import customtkinter as ctk

from covil.core.models import HistoryEntry
from covil.gui.theme import CORNER_RADIUS, PADDING, Fonts, Palette
from covil.gui.views.base_view import BaseView
from covil.utils.formatting import format_bytes, truncate


class HistoryView(BaseView):
    """Lists past downloads with search, refresh and clear actions."""

    key = "history"
    title = "History"
    subtitle = "Everything you've downloaded, newest first."

    def build(self) -> None:
        self.make_header()
        self._build_toolbar()
        self._body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))
        self._empty = ctk.CTkLabel(
            self._body,
            text="🕓  No downloads yet.",
            font=Fonts.BODY,
            text_color=Palette.TEXT_FAINT,
        )
        self._empty.pack(pady=60)

    def _build_toolbar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=PADDING * 2, pady=(0, PADDING))
        bar.grid_columnconfigure(0, weight=1)

        self._search = ctk.CTkEntry(
            bar,
            placeholder_text="Search history…",
            height=40,
            corner_radius=CORNER_RADIUS,
            font=Fonts.BODY,
        )
        self._search.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self._search.bind("<Return>", lambda _e: self._reload())

        ctk.CTkButton(
            bar, text="Refresh", width=88, height=40, corner_radius=CORNER_RADIUS,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT, font=Fonts.SMALL, command=self._reload,
        ).grid(row=0, column=1, padx=(0, 8))
        ctk.CTkButton(
            bar, text="Clear all", width=88, height=40, corner_radius=CORNER_RADIUS,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.ERROR,
            text_color=Palette.TEXT, font=Fonts.SMALL, command=self._clear_all,
        ).grid(row=0, column=2)

    def on_show(self) -> None:
        self._reload()

    # -- Data ---------------------------------------------------------------
    def _reload(self) -> None:
        term = self._search.get().strip()
        controller = self.context.controller

        def load() -> list[HistoryEntry]:
            if term:
                return controller.search_history(term)
            return controller.recent_history(limit=300)

        self.context.runner.run(load, on_success=self._render, on_error=lambda _e: None)

    def _render(self, entries: list[HistoryEntry]) -> None:
        for child in self._body.winfo_children():
            if child is not self._empty:
                child.destroy()
        if not entries:
            self._empty.pack(pady=60)
            return
        self._empty.pack_forget()
        fav_keys = self.context.controller.favorite_keys()
        for entry in entries:
            self._build_row(entry, fav_keys)

    def _build_row(self, entry: HistoryEntry, fav_keys: set[tuple[str, str]]) -> None:
        row = ctk.CTkFrame(self._body, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        row.pack(fill="x", pady=5)
        row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            row,
            text=truncate(f"{entry.artist} — {entry.title}", 54),
            font=Fonts.BODY_BOLD,
            text_color=Palette.TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))

        meta = [
            entry.source,
            entry.audio_format.value.upper(),
            entry.downloaded_at.strftime("%Y-%m-%d %H:%M"),
        ]
        if entry.file_size_bytes:
            meta.append(format_bytes(entry.file_size_bytes))
        ctk.CTkLabel(
            row,
            text="   •   ".join(meta),
            font=Fonts.CAPTION,
            text_color=Palette.TEXT_MUTED,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))

        is_fav = (entry.title, entry.artist) in fav_keys
        self._make_star(row, entry, is_fav).grid(row=0, column=1, rowspan=2)

        playable = bool(entry.file_path and Path(entry.file_path).exists())
        play_btn = ctk.CTkButton(
            row, text="▶", width=40, height=30, corner_radius=8, font=Fonts.CAPTION,
            command=lambda: self.context.play(
                entry.file_path, f"{entry.artist} — {entry.title}"
            ),
        )
        if not playable:
            play_btn.configure(state="disabled")
        play_btn.grid(row=0, column=2, rowspan=2, padx=8)

        ctk.CTkButton(
            row, text="Open folder", width=100, height=30, corner_radius=8,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT, font=Fonts.CAPTION,
            command=lambda p=entry.file_path: self._open_folder(p),
        ).grid(row=0, column=3, rowspan=2, padx=(0, 16))

    def _make_star(
        self, row: ctk.CTkBaseClass, entry: HistoryEntry, is_fav: bool
    ) -> ctk.CTkButton:
        button = ctk.CTkButton(
            row, text="★" if is_fav else "☆", width=36, height=30, corner_radius=8,
            fg_color="transparent", hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.WARNING if is_fav else Palette.TEXT_FAINT,
            font=(Fonts.BODY[0], 16),
        )

        def toggle() -> None:
            now = self.context.controller.toggle_favorite(
                entry.title, entry.artist,
                source_url=entry.source_url, file_path=entry.file_path,
            )
            button.configure(
                text="★" if now else "☆",
                text_color=Palette.WARNING if now else Palette.TEXT_FAINT,
            )

        button.configure(command=toggle)
        return button

    # -- Actions ------------------------------------------------------------
    def _clear_all(self) -> None:
        self.context.controller.clear_history()
        self._render([])
        self.notify("History cleared.", "info")

    def _open_folder(self, file_path: str) -> None:
        folder = Path(file_path).parent
        if not folder.exists():
            self.notify("That folder no longer exists.", "warning")
            return
        try:
            os.startfile(str(folder))  # type: ignore[attr-defined]
        except (OSError, AttributeError):
            self.notify("Could not open the folder.", "error")
