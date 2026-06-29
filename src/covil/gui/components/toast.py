"""Lightweight, auto-dismissing toast notifications."""

from __future__ import annotations

import customtkinter as ctk

from covil.gui.theme import Fonts, Palette

_LEVEL_COLORS = {
    "info": Palette.INFO,
    "success": Palette.SUCCESS,
    "warning": Palette.WARNING,
    "error": Palette.ERROR,
}
_LEVEL_ICONS = {
    "info": "ℹ",
    "success": "✓",
    "warning": "⚠",
    "error": "✕",
}


class Toaster:
    """Shows transient messages stacked at the bottom-right of a parent widget."""

    def __init__(self, parent: ctk.CTkBaseClass, *, lifetime_ms: int = 4000) -> None:
        self._parent = parent
        self._lifetime_ms = lifetime_ms
        self._toasts: list[ctk.CTkFrame] = []

    def show(self, message: str, level: str = "info") -> None:
        """Display ``message`` with a severity ``level``."""
        accent = _LEVEL_COLORS.get(level, Palette.INFO)
        icon = _LEVEL_ICONS.get(level, "ℹ")

        toast = ctk.CTkFrame(
            self._parent,
            fg_color=Palette.SURFACE_ALT,
            corner_radius=10,
            border_width=1,
            border_color=accent,
        )
        ctk.CTkLabel(
            toast, text=icon, font=(Fonts.BODY[0], 16, "bold"), text_color=accent
        ).pack(side="left", padx=(14, 8), pady=12)
        ctk.CTkLabel(
            toast,
            text=message,
            font=Fonts.SMALL,
            text_color=Palette.TEXT,
            wraplength=320,
            justify="left",
        ).pack(side="left", padx=(0, 16), pady=12)

        self._toasts.append(toast)
        self._reflow()
        self._parent.after(self._lifetime_ms, lambda: self._dismiss(toast))

    def _dismiss(self, toast: ctk.CTkFrame) -> None:
        if toast in self._toasts:
            self._toasts.remove(toast)
        try:
            toast.destroy()
        except Exception:  # noqa: BLE001 - already gone
            pass
        self._reflow()

    def _reflow(self) -> None:
        offset = 0.0
        for toast in reversed(self._toasts):
            toast.place(relx=1.0, rely=1.0, x=-20, y=-20 - int(offset), anchor="se")
            try:
                self._parent.update_idletasks()
                offset += toast.winfo_reqheight() + 10
            except Exception:  # noqa: BLE001
                offset += 64
