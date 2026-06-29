"""Home view: paste a link, preview it, then download."""

from __future__ import annotations

import customtkinter as ctk

from covil.core.exceptions import CovilError
from covil.core.models import MediaPreview
from covil.gui.components.options_bar import OptionsBar
from covil.gui.components.preview_card import PreviewCard
from covil.gui.components.url_bar import UrlBar
from covil.gui.theme import PADDING, Fonts, Palette
from covil.gui.views.base_view import BaseView


class HomeView(BaseView):
    """The default landing view that drives the core download flow."""

    key = "home"
    title = "Home"
    subtitle = "Paste a YouTube or Spotify link to get started."

    def build(self) -> None:
        self.make_header()
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))

        settings = self.context.controller.settings

        self._url_bar = UrlBar(body, on_submit=self._on_preview)
        self._url_bar.pack(fill="x", pady=(0, 14))

        self._options_bar = OptionsBar(
            body,
            initial_dir=settings.download_directory,
            initial_format=settings.audio_format,
            on_change=self._on_options_changed,
        )
        self._options_bar.pack(fill="x", pady=(0, 18))

        self._hint = ctk.CTkLabel(
            body,
            text="🎧  Your preview will appear here.",
            font=Fonts.BODY,
            text_color=Palette.TEXT_FAINT,
        )
        self._hint.pack(pady=60)

        self._preview_card = PreviewCard(
            body, images=self.context.images, on_download=self._on_download
        )
        self._preview: MediaPreview | None = None

    # -- Preview ------------------------------------------------------------
    def _on_preview(self, url: str) -> None:
        self._url_bar.set_busy(True)
        self._preview_card.pack_forget()
        self._show_hint("🔎  Resolving link…")
        self.context.runner.run(
            lambda: self.context.controller.preview(url),
            on_success=self._on_preview_ready,
            on_error=self._on_preview_error,
        )

    def _on_preview_ready(self, preview: MediaPreview) -> None:
        self._url_bar.set_busy(False)
        self._preview = preview
        self._hint.pack_forget()
        settings = self.context.controller.settings
        self._preview_card.show(
            preview, self._options_bar.audio_format(), settings.audio_quality_kbps
        )
        self._preview_card.pack(fill="x")

    def _on_preview_error(self, exc: Exception) -> None:
        self._url_bar.set_busy(False)
        message = exc.user_message if isinstance(exc, CovilError) else str(exc)
        self._show_hint("⚠  " + message)
        self.notify(message, "error")

    # -- Download -----------------------------------------------------------
    def _on_download(self) -> None:
        if self._preview is None:
            return
        controller = self.context.controller
        if not controller.ffmpeg_available():
            self.notify(
                "FFmpeg is required to convert audio. Set it in Settings.", "error"
            )
            return

        request = controller.build_request(
            self._preview,
            audio_format=self._options_bar.audio_format(),
            destination_dir=self._options_bar.destination(),
        )
        tasks = controller.enqueue(request)
        self._preview_card.set_downloading(True)
        self.notify(f"Added {len(tasks)} item(s) to the queue.", "success")
        self.context.navigate("downloads")

    # -- Options ------------------------------------------------------------
    def _on_options_changed(self) -> None:
        controller = self.context.controller
        # The chosen folder/format become the persisted defaults.
        controller.remember_download_directory(self._options_bar.destination())
        controller.remember_audio_format(self._options_bar.audio_format())
        if self._preview is not None:
            self._preview_card.update_estimate(
                self._options_bar.audio_format(), controller.settings.audio_quality_kbps
            )

    # -- Helpers ------------------------------------------------------------
    def _show_hint(self, text: str) -> None:
        self._hint.configure(text=text)
        if not self._hint.winfo_ismapped():
            self._hint.pack(pady=60)
