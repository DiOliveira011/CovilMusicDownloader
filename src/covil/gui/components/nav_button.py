"""A sidebar navigation button with an active/selected state."""

from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from covil.gui.theme import Fonts, Palette


class NavButton(ctk.CTkButton):
    """A left-aligned, icon + label navigation entry for the sidebar."""

    def __init__(
        self,
        master: ctk.CTkBaseClass,
        *,
        text: str,
        icon: str = "",
        command: Callable[[], None] | None = None,
    ) -> None:
        label = f"  {icon}   {text}" if icon else f"  {text}"
        super().__init__(
            master,
            text=label,
            anchor="w",
            height=42,
            corner_radius=8,
            fg_color="transparent",
            hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT_MUTED,
            font=Fonts.NAV,
            command=command,
        )
        self._active = False

    def set_active(self, active: bool) -> None:
        """Toggle the highlighted/selected appearance."""
        if active == self._active:
            return
        self._active = active
        if active:
            self.configure(
                fg_color=Palette.SURFACE_ALT,
                text_color=Palette.TEXT,
                hover_color=Palette.SURFACE_ALT,
            )
        else:
            self.configure(
                fg_color="transparent",
                text_color=Palette.TEXT_MUTED,
                hover_color=Palette.SURFACE_HOVER,
            )
