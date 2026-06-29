"""About view: app information, credits and roadmap."""

from __future__ import annotations

import webbrowser

import customtkinter as ctk

from covil.config.constants import (
    APP_DESCRIPTION,
    APP_NAME,
    APP_REPOSITORY,
    APP_VERSION,
)
from covil.gui.theme import CORNER_RADIUS, Fonts, Palette
from covil.gui.views.base_view import BaseView

_ROADMAP = [
    ("V1", "YouTube downloader", True),
    ("V2", "Preview, Library, History", True),
    ("V3", "Spotify & in-app Search", True),
    ("V4", "Built-in player, auto-updater, favourites", True),
]
_STACK = [
    "Python 3.12+", "CustomTkinter", "yt-dlp", "FFmpeg",
    "SQLite", "Mutagen", "Pillow", "Spotipy",
]


class AboutView(BaseView):
    """Static information about the application."""

    key = "about"
    title = "About"
    subtitle = "Covil Music Downloader"

    def build(self) -> None:
        self.make_header()
        body = self.make_scroll_body()

        hero = ctk.CTkFrame(body, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        hero.pack(fill="x", pady=(0, 14))
        ctk.CTkLabel(
            hero, text="🎵  Covil", font=(Fonts.DISPLAY[0], 30, "bold"),
            text_color=Palette.ACCENT, anchor="w",
        ).pack(fill="x", padx=20, pady=(20, 0))
        ctk.CTkLabel(
            hero, text=f"{APP_NAME}  •  v{APP_VERSION}", font=Fonts.BODY,
            text_color=Palette.TEXT_MUTED, anchor="w",
        ).pack(fill="x", padx=20, pady=(2, 0))
        ctk.CTkLabel(
            hero, text=APP_DESCRIPTION, font=Fonts.BODY, text_color=Palette.TEXT,
            anchor="w", justify="left", wraplength=620,
        ).pack(fill="x", padx=20, pady=(10, 4))
        button_row = ctk.CTkFrame(hero, fg_color="transparent")
        button_row.pack(anchor="w", padx=20, pady=(8, 20))
        ctk.CTkButton(
            button_row, text="View on GitHub", width=150, height=36,
            corner_radius=CORNER_RADIUS, font=Fonts.SMALL,
            command=lambda: webbrowser.open(APP_REPOSITORY),
        ).pack(side="left")
        self._update_btn = ctk.CTkButton(
            button_row, text="Check for updates", width=160, height=36,
            corner_radius=CORNER_RADIUS, fg_color=Palette.SURFACE_ALT,
            hover_color=Palette.SURFACE_HOVER, text_color=Palette.TEXT,
            font=Fonts.SMALL, command=self._check_updates,
        )
        self._update_btn.pack(side="left", padx=(10, 0))

        self._card_list(body, "Built with", _STACK)
        self._roadmap_card(body)

        ctk.CTkLabel(
            body,
            text=(
                "Use this tool only for content you own or that is licensed for "
                "offline use. Respect YouTube's and Spotify's terms of service."
            ),
            font=Fonts.CAPTION, text_color=Palette.TEXT_FAINT,
            wraplength=620, justify="left", anchor="w",
        ).pack(fill="x", pady=(14, 20))

    # -- Updates ------------------------------------------------------------
    def _check_updates(self) -> None:
        self._update_btn.configure(state="disabled", text="Checking…")
        self.context.runner.run(
            self.context.controller.check_for_updates,
            on_success=self._on_update_result,
            on_error=lambda _e: self._reset_update_btn("Check failed"),
        )

    def _on_update_result(self, info: object | None) -> None:
        self._reset_update_btn()
        if info is None:
            self.notify("You're on the latest version.", "success")
            return
        webbrowser.open(getattr(info, "url", APP_REPOSITORY))
        self.notify(f"Update available: v{getattr(info, 'version', '?')}", "info")

    def _reset_update_btn(self, label: str = "Check for updates") -> None:
        self._update_btn.configure(state="normal", text=label)

    def _card_list(self, body: ctk.CTkBaseClass, title: str, items: list[str]) -> None:
        ctk.CTkLabel(
            body, text=title, font=Fonts.HEADING, text_color=Palette.ACCENT, anchor="w"
        ).pack(fill="x", pady=(8, 6))
        card = ctk.CTkFrame(body, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        card.pack(fill="x")
        chips = ctk.CTkFrame(card, fg_color="transparent")
        chips.pack(fill="x", padx=14, pady=14)
        for item in items:
            ctk.CTkLabel(
                chips, text=f" {item} ", font=Fonts.SMALL, text_color=Palette.TEXT,
                fg_color=Palette.SURFACE_ALT, corner_radius=8, height=28,
            ).pack(side="left", padx=4, pady=4)

    def _roadmap_card(self, body: ctk.CTkBaseClass) -> None:
        ctk.CTkLabel(
            body, text="Roadmap", font=Fonts.HEADING, text_color=Palette.ACCENT, anchor="w"
        ).pack(fill="x", pady=(14, 6))
        card = ctk.CTkFrame(body, fg_color=Palette.SURFACE, corner_radius=CORNER_RADIUS)
        card.pack(fill="x")
        for version, scope, done in _ROADMAP:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=8)
            mark = "✓" if done else "•"
            color = Palette.SUCCESS if done else Palette.TEXT_FAINT
            ctk.CTkLabel(
                row, text=f"{mark}  {version}", font=Fonts.BODY_BOLD,
                text_color=color, width=70, anchor="w",
            ).pack(side="left")
            ctk.CTkLabel(
                row, text=scope, font=Fonts.BODY, text_color=Palette.TEXT, anchor="w"
            ).pack(side="left", padx=10)
