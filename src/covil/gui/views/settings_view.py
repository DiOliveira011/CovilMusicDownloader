"""Settings view: edit and persist user preferences."""

from __future__ import annotations

from dataclasses import replace
from tkinter import filedialog

import customtkinter as ctk

from covil.config.constants import MAX_ALLOWED_CONCURRENT_DOWNLOADS
from covil.core.enums import AudioFormat, Language, ThemeMode
from covil.gui.theme import CORNER_RADIUS, Fonts, Palette
from covil.gui.views.base_view import BaseView

_QUALITY_OPTIONS = ["128", "192", "256", "320"]
_FORMAT_LABELS = {
    "MP3": AudioFormat.MP3,
    "FLAC": AudioFormat.FLAC,
    "WAV": AudioFormat.WAV,
    "MP4": AudioFormat.MP4,
}
_LABEL_BY_FORMAT = {v: k for k, v in _FORMAT_LABELS.items()}
_THEME_LABELS = {"Dark": ThemeMode.DARK, "Light": ThemeMode.LIGHT, "System": ThemeMode.SYSTEM}
_LABEL_BY_THEME = {v: k for k, v in _THEME_LABELS.items()}


class SettingsView(BaseView):
    """A scrollable form bound to the application's settings."""

    key = "settings"
    title = "Settings"
    subtitle = "Tune Covil to your liking. Changes are saved on this device."

    def build(self) -> None:
        self.make_header()
        body = self.make_scroll_body()
        settings = self.context.controller.settings

        # --- Downloads -----------------------------------------------------
        downloads = self._section(body, "Downloads")
        self._folder_var = ctk.StringVar(value=settings.download_directory)
        self._row_path(downloads, "Default folder", self._folder_var, self._pick_folder)

        self._format = self._row_segmented(
            downloads, "Default format", list(_FORMAT_LABELS),
            _LABEL_BY_FORMAT.get(settings.audio_format, "MP3"),
        )
        self._quality = self._row_option(
            downloads, "MP3 quality (kbps)", _QUALITY_OPTIONS,
            str(settings.audio_quality_kbps),
        )
        self._concurrency = self._row_option(
            downloads, "Simultaneous downloads",
            [str(i) for i in range(1, MAX_ALLOWED_CONCURRENT_DOWNLOADS + 1)],
            str(settings.max_concurrent_downloads),
        )
        self._subfolders = self._row_switch(
            downloads, "Create a subfolder per playlist/album",
            settings.create_collection_subfolders,
        )

        # --- Metadata ------------------------------------------------------
        metadata = self._section(body, "Metadata")
        self._meta = self._row_switch(
            metadata, "Embed title, artist, album & year", settings.embed_metadata
        )
        self._thumb = self._row_switch(
            metadata, "Embed cover art", settings.embed_thumbnail
        )

        # --- Appearance ----------------------------------------------------
        appearance = self._section(body, "Appearance")
        self._theme = self._row_segmented(
            appearance, "Theme", list(_THEME_LABELS),
            _LABEL_BY_THEME.get(settings.theme_mode, "Dark"),
        )
        self._language = self._row_option(
            appearance, "Language", [lang.display_name for lang in Language],
            settings.language.display_name,
        )

        # --- FFmpeg --------------------------------------------------------
        ffmpeg = self._section(body, "FFmpeg")
        self._ffmpeg_var = ctk.StringVar(value=settings.ffmpeg_path or "")
        self._row_path(
            ffmpeg, "FFmpeg path (blank = auto)", self._ffmpeg_var,
            self._pick_ffmpeg, browse_file=True,
        )
        self._ffmpeg_status = ctk.CTkLabel(
            ffmpeg, text="", font=Fonts.CAPTION, anchor="w"
        )
        self._ffmpeg_status.pack(fill="x", padx=16, pady=(0, 12))

        # --- Spotify -------------------------------------------------------
        spotify = self._section(body, "Spotify")
        self._spotify_id = self._row_entry(
            spotify, "Client ID", settings.spotify_client_id
        )
        self._spotify_secret = self._row_entry(
            spotify, "Client Secret", settings.spotify_client_secret, secret=True
        )
        self._updates = self._row_switch(
            spotify, "Check for updates on startup", settings.check_updates
        )

        # --- Actions -------------------------------------------------------
        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.pack(fill="x", pady=(8, 20))
        ctk.CTkButton(
            actions, text="Save changes", height=42, corner_radius=CORNER_RADIUS,
            font=Fonts.SUBHEADING, command=self._save,
        ).pack(side="right")
        ctk.CTkButton(
            actions, text="Reset to defaults", height=42, width=160,
            corner_radius=CORNER_RADIUS, fg_color=Palette.SURFACE_ALT,
            hover_color=Palette.SURFACE_HOVER, text_color=Palette.TEXT,
            font=Fonts.BODY, command=self._reset,
        ).pack(side="right", padx=(0, 10))

        self._refresh_ffmpeg_status()

    def on_show(self) -> None:
        self._refresh_ffmpeg_status()

    # -- Row builders -------------------------------------------------------
    def _section(self, parent: ctk.CTkBaseClass, title: str) -> ctk.CTkFrame:
        ctk.CTkLabel(
            parent, text=title, font=Fonts.HEADING, text_color=Palette.ACCENT, anchor="w"
        ).pack(fill="x", pady=(14, 6))
        card = ctk.CTkFrame(parent, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        card.pack(fill="x")
        return card

    def _label(self, card: ctk.CTkBaseClass, text: str) -> ctk.CTkFrame:
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=10)
        row.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            row, text=text, font=Fonts.BODY, text_color=Palette.TEXT, anchor="w"
        ).grid(row=0, column=0, sticky="w")
        return row

    def _row_segmented(
        self, card: ctk.CTkBaseClass, text: str, values: list[str], initial: str
    ) -> ctk.CTkSegmentedButton:
        row = self._label(card, text)
        widget = ctk.CTkSegmentedButton(row, values=values, font=Fonts.SMALL)
        widget.set(initial)
        widget.grid(row=0, column=1, sticky="e")
        return widget

    def _row_option(
        self, card: ctk.CTkBaseClass, text: str, values: list[str], initial: str
    ) -> ctk.CTkOptionMenu:
        row = self._label(card, text)
        widget = ctk.CTkOptionMenu(row, values=values, font=Fonts.SMALL, width=140)
        widget.set(initial)
        widget.grid(row=0, column=1, sticky="e")
        return widget

    def _row_switch(self, card: ctk.CTkBaseClass, text: str, initial: bool) -> ctk.CTkSwitch:
        row = self._label(card, text)
        widget = ctk.CTkSwitch(row, text="")
        widget.grid(row=0, column=1, sticky="e")
        if initial:
            widget.select()
        else:
            widget.deselect()
        return widget

    def _row_entry(
        self, card: ctk.CTkBaseClass, text: str, initial: str, *, secret: bool = False
    ) -> ctk.CTkEntry:
        row = self._label(card, text)
        widget = ctk.CTkEntry(
            row, width=260, font=Fonts.SMALL, show="•" if secret else ""
        )
        widget.insert(0, initial)
        widget.grid(row=0, column=1, sticky="e")
        return widget

    def _row_path(
        self,
        card: ctk.CTkBaseClass,
        text: str,
        var: ctk.StringVar,
        browse,
        *,
        browse_file: bool = False,
    ) -> None:
        row = self._label(card, text)
        entry = ctk.CTkEntry(row, textvariable=var, width=240, font=Fonts.SMALL)
        entry.grid(row=0, column=1, sticky="e", padx=(0, 8))
        ctk.CTkButton(
            row, text="Browse", width=80, height=28, corner_radius=8,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT, font=Fonts.CAPTION, command=browse,
        ).grid(row=0, column=2, sticky="e")

    # -- Pickers ------------------------------------------------------------
    def _pick_folder(self) -> None:
        selected = filedialog.askdirectory(initialdir=self._folder_var.get() or None)
        if selected:
            self._folder_var.set(selected)

    def _pick_ffmpeg(self) -> None:
        selected = filedialog.askopenfilename(
            title="Select ffmpeg executable",
            filetypes=[("Executable", "*.exe"), ("All files", "*.*")],
        )
        if selected:
            self._ffmpeg_var.set(selected)

    # -- Persistence --------------------------------------------------------
    def _save(self) -> None:
        manager = self.context.controller.settings_manager
        language = next(
            (lang for lang in Language if lang.display_name == self._language.get()),
            Language.EN,
        )
        new_settings = replace(
            manager.current,
            download_directory=self._folder_var.get().strip()
            or manager.current.download_directory,
            audio_format=_FORMAT_LABELS.get(self._format.get(), AudioFormat.MP3),
            audio_quality_kbps=int(self._quality.get()),
            max_concurrent_downloads=int(self._concurrency.get()),
            theme_mode=_THEME_LABELS.get(self._theme.get(), ThemeMode.DARK),
            language=language,
            create_collection_subfolders=bool(self._subfolders.get()),
            embed_metadata=bool(self._meta.get()),
            embed_thumbnail=bool(self._thumb.get()),
            check_updates=bool(self._updates.get()),
            ffmpeg_path=self._ffmpeg_var.get().strip() or None,
            spotify_client_id=self._spotify_id.get().strip(),
            spotify_client_secret=self._spotify_secret.get().strip(),
        )
        manager.replace(new_settings)
        ctk.set_appearance_mode(new_settings.theme_mode.value)
        self.notify("Settings saved.", "success")
        self._refresh_ffmpeg_status()

    def _reset(self) -> None:
        self.context.controller.settings_manager.reset()
        self.notify("Settings reset. Reopen this tab to see defaults.", "info")
        self._refresh_ffmpeg_status()

    def _refresh_ffmpeg_status(self) -> None:
        if not hasattr(self, "_ffmpeg_status"):
            return
        available = self.context.controller.ffmpeg_available()
        if available:
            self._ffmpeg_status.configure(
                text="✓  FFmpeg detected and ready.", text_color=Palette.SUCCESS
            )
        else:
            self._ffmpeg_status.configure(
                text="✕  FFmpeg not found — downloads will fail until it's installed.",
                text_color=Palette.ERROR,
            )
