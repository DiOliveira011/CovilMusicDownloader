"""Search view: query YouTube directly and download results in-app."""

from __future__ import annotations

import customtkinter as ctk

from covil.core.exceptions import CovilError
from covil.core.models import SearchResult
from covil.gui.components.result_item import ResultItem
from covil.gui.theme import CORNER_RADIUS, PADDING, Fonts, Palette
from covil.gui.views.base_view import BaseView


class SearchView(BaseView):
    """Lets the user search YouTube and queue any result with one click."""

    key = "search"
    title = "Search"
    subtitle = "Find music on YouTube without leaving the app."

    def build(self) -> None:
        self.make_header()
        self._build_search_bar()
        self._results = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self._results.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))
        self._status = ctk.CTkLabel(
            self._results,
            text="🔍  Search for a song, artist or album.",
            font=Fonts.BODY,
            text_color=Palette.TEXT_FAINT,
        )
        self._status.pack(pady=60)

    def _build_search_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=PADDING * 2, pady=(0, PADDING))
        bar.grid_columnconfigure(0, weight=1)

        self._entry = ctk.CTkEntry(
            bar,
            placeholder_text="Search YouTube…",
            height=46,
            corner_radius=CORNER_RADIUS,
            font=Fonts.BODY,
        )
        self._entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        self._entry.bind("<Return>", lambda _e: self._on_search())

        self._button = ctk.CTkButton(
            bar,
            text="Search",
            width=120,
            height=46,
            corner_radius=CORNER_RADIUS,
            font=Fonts.BODY_BOLD,
            command=self._on_search,
        )
        self._button.grid(row=0, column=1)

    # -- Behaviour ----------------------------------------------------------
    def _on_search(self) -> None:
        query = self._entry.get().strip()
        if not query:
            return
        self._button.configure(state="disabled", text="Searching…")
        self._clear_results()
        self._set_status("⏳  Searching…")
        self.context.runner.run(
            lambda: self.context.controller.search(query, limit=25),
            on_success=self._show_results,
            on_error=self._on_error,
        )

    def _show_results(self, results: list[SearchResult]) -> None:
        self._button.configure(state="normal", text="Search")
        self._clear_results()
        if not results:
            self._set_status("😕  No results found.")
            return
        self._status.pack_forget()
        for result in results:
            ResultItem(
                self._results,
                result,
                images=self.context.images,
                on_download=self._download_result,
            ).pack(fill="x", pady=6)

    def _download_result(self, result: SearchResult) -> None:
        controller = self.context.controller
        if not controller.ffmpeg_available():
            self.notify("FFmpeg is required. Set it in Settings.", "error")
            return
        controller.enqueue_track(result.to_track())
        self.notify(f"Added “{result.title}” to the queue.", "success")

    def _on_error(self, exc: Exception) -> None:
        self._button.configure(state="normal", text="Search")
        message = exc.user_message if isinstance(exc, CovilError) else str(exc)
        self._set_status("⚠  " + message)
        self.notify(message, "error")

    # -- Helpers ------------------------------------------------------------
    def _clear_results(self) -> None:
        for child in self._results.winfo_children():
            if child is not self._status:
                child.destroy()

    def _set_status(self, text: str) -> None:
        self._status.configure(text=text)
        if not self._status.winfo_ismapped():
            self._status.pack(pady=60)
