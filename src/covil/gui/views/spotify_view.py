"""Spotify view: resolve Spotify links and download via YouTube."""

from __future__ import annotations

import customtkinter as ctk

from covil.core.exceptions import CovilError
from covil.core.models import MediaPreview
from covil.gui.components.options_bar import OptionsBar
from covil.gui.components.preview_card import PreviewCard
from covil.gui.components.url_bar import UrlBar
from covil.gui.theme import CORNER_RADIUS, PADDING, Fonts, Palette
from covil.gui.views.base_view import BaseView


class SpotifyView(BaseView):
    """Paste a Spotify track/album/playlist link to fetch the audio."""

    key = "spotify"
    title = "Spotify"
    subtitle = "Resolve Spotify tracks and playlists, then grab the audio."

    def build(self) -> None:
        self.make_header()
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))

        self._status_banner = ctk.CTkFrame(
            body, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS
        )
        self._status_banner.pack(fill="x", pady=(0, 14))
        self._status_label = ctk.CTkLabel(
            self._status_banner,
            text="",
            font=Fonts.SMALL,
            text_color=Palette.TEXT_MUTED,
            anchor="w",
            justify="left",
        )
        self._status_label.pack(side="left", padx=16, pady=12)
        ctk.CTkButton(
            self._status_banner, text="Settings", width=92, height=30, corner_radius=8,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT, font=Fonts.CAPTION,
            command=lambda: self.context.navigate("settings"),
        ).pack(side="right", padx=16, pady=12)

        settings = self.context.controller.settings
        self._url_bar = UrlBar(
            body,
            on_submit=self._on_preview,
            placeholder="Paste a Spotify track, album or playlist link…",
        )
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
            text="🟢  Spotify previews appear here.",
            font=Fonts.BODY,
            text_color=Palette.TEXT_FAINT,
        )
        self._hint.pack(pady=50)

        self._preview_card = PreviewCard(
            body, images=self.context.images, on_download=self._on_download
        )
        self._preview: MediaPreview | None = None

    def on_show(self) -> None:
        self._refresh_status()

    # -- Status -------------------------------------------------------------
    def _refresh_status(self) -> None:
        if self.context.controller.spotify_configured():
            self._status_label.configure(
                text="✓  Spotify credentials configured.",
                text_color=Palette.SUCCESS,
            )
        else:
            self._status_label.configure(
                text=(
                    "⚠  No Spotify credentials yet. Add a Client ID & Secret in "
                    "Settings to enable Spotify links."
                ),
                text_color=Palette.WARNING,
            )

    # -- Preview / download (mirrors Home, Spotify-flavoured) ---------------
    def _on_preview(self, url: str) -> None:
        if not self.context.controller.spotify_configured():
            self.notify("Add Spotify credentials in Settings first.", "warning")
            return
        self._url_bar.set_busy(True)
        self._preview_card.pack_forget()
        self._set_hint("🔎  Resolving Spotify link…")
        self.context.runner.run(
            lambda: self.context.controller.preview(url),
            on_success=self._on_ready,
            on_error=self._on_error,
        )

    def _on_ready(self, preview: MediaPreview) -> None:
        self._url_bar.set_busy(False)
        self._preview = preview
        self._hint.pack_forget()
        settings = self.context.controller.settings
        self._preview_card.show(
            preview, self._options_bar.audio_format(), settings.audio_quality_kbps
        )
        self._preview_card.pack(fill="x")

    def _on_error(self, exc: Exception) -> None:
        self._url_bar.set_busy(False)
        message = exc.user_message if isinstance(exc, CovilError) else str(exc)
        self._set_hint("⚠  " + message)
        self.notify(message, "error")

    def _on_download(self) -> None:
        if self._preview is None:
            return
        controller = self.context.controller
        if not controller.ffmpeg_available():
            self.notify("FFmpeg is required. Set it in Settings.", "error")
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

    def _on_options_changed(self) -> None:
        controller = self.context.controller
        controller.remember_download_directory(self._options_bar.destination())
        controller.remember_audio_format(self._options_bar.audio_format())
        if self._preview is not None:
            self._preview_card.update_estimate(
                self._options_bar.audio_format(), controller.settings.audio_quality_kbps
            )

    def _set_hint(self, text: str) -> None:
        self._hint.configure(text=text)
        if not self._hint.winfo_ismapped():
            self._hint.pack(pady=50)
