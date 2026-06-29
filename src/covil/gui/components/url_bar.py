"""The URL input row: entry + paste + preview action."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from covil.gui.theme import CORNER_RADIUS, Fonts, Palette


class UrlBar(ctk.CTkFrame):
    """An entry for pasting links, with Paste and Preview buttons."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        on_submit: Callable[[str], None],
        placeholder: str = "Paste a YouTube or Spotify link…",
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_submit = on_submit

        self.grid_columnconfigure(0, weight=1)

        self._entry = ctk.CTkEntry(
            self,
            placeholder_text=placeholder,
            height=46,
            corner_radius=CORNER_RADIUS,
            font=Fonts.BODY,
        )
        self._entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self._entry.bind("<Return>", lambda _e: self.submit())

        self._paste_btn = ctk.CTkButton(
            self,
            text="Paste",
            width=88,
            height=46,
            corner_radius=CORNER_RADIUS,
            fg_color=Palette.SURFACE_ALT,
            hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT,
            font=Fonts.BODY_BOLD,
            command=self.paste,
        )
        self._paste_btn.grid(row=0, column=1, padx=(0, 10))

        self._submit_btn = ctk.CTkButton(
            self,
            text="Preview",
            width=120,
            height=46,
            corner_radius=CORNER_RADIUS,
            font=Fonts.BODY_BOLD,
            command=self.submit,
        )
        self._submit_btn.grid(row=0, column=2)

    # -- API ----------------------------------------------------------------
    def get_url(self) -> str:
        return self._entry.get().strip()

    def set_url(self, url: str) -> None:
        self._entry.delete(0, "end")
        self._entry.insert(0, url)

    def set_busy(self, busy: bool) -> None:
        """Disable inputs while a preview is loading."""
        state = "disabled" if busy else "normal"
        self._submit_btn.configure(
            state=state, text="Loading…" if busy else "Preview"
        )
        self._paste_btn.configure(state=state)

    def submit(self) -> None:
        url = self.get_url()
        if url:
            self._on_submit(url)

    def paste(self) -> None:
        try:
            text = self.clipboard_get()
        except Exception:  # noqa: BLE001 - empty/unsupported clipboard
            return
        if text:
            self.set_url(text.strip())
            self.submit()
