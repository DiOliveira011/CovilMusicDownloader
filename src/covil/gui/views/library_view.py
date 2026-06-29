"""Library view: scan the downloads folder, play and favourite tracks."""

from __future__ import annotations

import customtkinter as ctk

from covil.core.models import LibraryItem
from covil.gui.theme import CORNER_RADIUS, PADDING, Fonts, Palette
from covil.gui.views.base_view import BaseView
from covil.utils.formatting import format_count, format_duration, truncate


class LibraryView(BaseView):
    """Browses downloaded audio files and lets the user play/favourite them."""

    key = "library"
    title = "Library"
    subtitle = "Your downloaded music collection."

    def build(self) -> None:
        self.make_header()
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=PADDING * 2, pady=(0, PADDING))
        self._summary = ctk.CTkLabel(
            bar, text="", font=Fonts.SMALL, text_color=Palette.TEXT_MUTED
        )
        self._summary.pack(side="left")
        ctk.CTkButton(
            bar, text="Rescan", width=92, height=36, corner_radius=CORNER_RADIUS,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT, font=Fonts.SMALL, command=self._reload,
        ).pack(side="right")

        self._body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._body.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))
        self._empty = ctk.CTkLabel(
            self._body,
            text="📚  No music found yet. Download something first!",
            font=Fonts.BODY,
            text_color=Palette.TEXT_FAINT,
        )
        self._empty.pack(pady=60)

    def on_show(self) -> None:
        self._reload()

    # -- Data ---------------------------------------------------------------
    def _reload(self) -> None:
        self._summary.configure(text="Scanning…")
        self.context.runner.run(
            self.context.controller.scan_library,
            on_success=self._render,
            on_error=lambda _e: self._summary.configure(text="Scan failed."),
        )

    def _render(self, items: list[LibraryItem]) -> None:
        for child in self._body.winfo_children():
            if child is not self._empty:
                child.destroy()
        self._summary.configure(text=format_count(len(items), "track"))
        if not items:
            self._empty.pack(pady=60)
            return
        self._empty.pack_forget()
        fav_keys = self.context.controller.favorite_keys()
        for item in items:
            self._build_row(item, fav_keys)

    def _build_row(self, item: LibraryItem, fav_keys: set[tuple[str, str]]) -> None:
        row = ctk.CTkFrame(self._body, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        row.pack(fill="x", pady=5)
        row.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            row,
            text=truncate(f"{item.artist} — {item.title}", 60),
            font=Fonts.BODY_BOLD,
            text_color=Palette.TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 0))

        meta = [item.audio_format.value.upper()]
        if item.album:
            meta.insert(0, item.album)
        if item.duration_seconds:
            meta.append(format_duration(item.duration_seconds))
        ctk.CTkLabel(
            row,
            text="   •   ".join(meta),
            font=Fonts.CAPTION,
            text_color=Palette.TEXT_MUTED,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 12))

        is_fav = (item.title, item.artist) in fav_keys
        self._make_star(row, item, is_fav).grid(row=0, column=1, rowspan=2, padx=(0, 4))
        ctk.CTkButton(
            row, text="▶  Play", width=92, height=30, corner_radius=8,
            font=Fonts.CAPTION,
            command=lambda: self.context.play(
                item.path, f"{item.artist} — {item.title}"
            ),
        ).grid(row=0, column=2, rowspan=2, padx=16)

    def _make_star(
        self, row: ctk.CTkBaseClass, item: LibraryItem, is_fav: bool
    ) -> ctk.CTkButton:
        button = ctk.CTkButton(
            row, text="★" if is_fav else "☆", width=36, height=30, corner_radius=8,
            fg_color="transparent", hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.WARNING if is_fav else Palette.TEXT_FAINT,
            font=(Fonts.BODY[0], 16),
        )

        def toggle() -> None:
            now = self.context.controller.toggle_favorite(
                item.title, item.artist, file_path=item.path
            )
            button.configure(
                text="★" if now else "☆",
                text_color=Palette.WARNING if now else Palette.TEXT_FAINT,
            )

        button.configure(command=toggle)
        return button
