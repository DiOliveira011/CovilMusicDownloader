"""The fixed left navigation sidebar."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import customtkinter as ctk

from covil.config.constants import APP_NAME, APP_VERSION
from covil.gui.components.nav_button import NavButton
from covil.gui.theme import SIDEBAR_WIDTH, Fonts, Palette


@dataclass(frozen=True, slots=True)
class NavItem:
    """A single navigation destination."""

    key: str
    label: str
    icon: str


class Sidebar(ctk.CTkFrame):
    """Fixed sidebar listing the app's sections."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        items: list[NavItem],
        on_select: Callable[[str], None],
    ) -> None:
        super().__init__(
            master, width=SIDEBAR_WIDTH, corner_radius=0, fg_color=Palette.SIDEBAR
        )
        self.grid_propagate(False)
        self._on_select = on_select
        self._buttons: dict[str, NavButton] = {}
        self._active_key: str | None = None

        self._build_header()
        self._build_nav(items)
        self._build_footer()

    # -- Construction -------------------------------------------------------
    def _build_header(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(22, 18))
        ctk.CTkLabel(
            header,
            text="🎵  Covil",
            font=(Fonts.TITLE[0], 22, "bold"),
            text_color=Palette.ACCENT,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            header,
            text="Music Downloader",
            font=Fonts.CAPTION,
            text_color=Palette.TEXT_FAINT,
            anchor="w",
        ).pack(fill="x")

    def _build_nav(self, items: list[NavItem]) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=12)
        for item in items:
            button = NavButton(
                container,
                text=item.label,
                icon=item.icon,
                command=lambda key=item.key: self.select(key),
            )
            button.pack(fill="x", pady=2)
            self._buttons[item.key] = button

    def _build_footer(self) -> None:
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.pack(fill="x", side="bottom", padx=18, pady=14)
        ctk.CTkLabel(
            footer,
            text=f"{APP_NAME}",
            font=Fonts.CAPTION,
            text_color=Palette.TEXT_FAINT,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            footer,
            text=f"v{APP_VERSION}",
            font=Fonts.CAPTION,
            text_color=Palette.TEXT_FAINT,
            anchor="w",
        ).pack(fill="x")

    # -- Behaviour ----------------------------------------------------------
    def select(self, key: str) -> None:
        """Activate the section ``key`` and notify the host."""
        if key not in self._buttons:
            return
        for button_key, button in self._buttons.items():
            button.set_active(button_key == key)
        if key != self._active_key:
            self._active_key = key
            self._on_select(key)
