"""Base class for all views.

Provides a consistent header and a lazy build/show lifecycle so views only
construct their widgets once and can refresh whenever they become visible.
"""

from __future__ import annotations

import customtkinter as ctk

from covil.gui.theme import PADDING, Fonts, Palette
from covil.gui.ui_context import UIContext


class BaseView(ctk.CTkFrame):
    """Common scaffold for a full-screen view."""

    #: Stable key used by the router/sidebar (overridden by subclasses).
    key: str = "base"
    #: Header title shown at the top of the view.
    title: str = ""
    #: Optional header subtitle.
    subtitle: str = ""

    def __init__(self, master: ctk.CTkBaseClass, context: UIContext) -> None:
        super().__init__(master, fg_color="transparent")
        self.context = context
        self._built = False

    # -- Lifecycle ----------------------------------------------------------
    def ensure_built(self) -> None:
        """Build the view once, on first display."""
        if self._built:
            return
        self._built = True
        self.build()

    def build(self) -> None:
        """Construct the view's widgets. Override in subclasses."""

    def on_show(self) -> None:
        """Called every time the view becomes visible. Override to refresh."""

    # -- Helpers ------------------------------------------------------------
    def make_header(self) -> ctk.CTkFrame:
        """Create and pack a standard header; returns the header frame."""
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=PADDING * 2, pady=(PADDING * 1.5, PADDING))
        ctk.CTkLabel(
            header,
            text=self.title,
            font=Fonts.DISPLAY,
            text_color=Palette.TEXT,
            anchor="w",
        ).pack(fill="x")
        if self.subtitle:
            ctk.CTkLabel(
                header,
                text=self.subtitle,
                font=Fonts.BODY,
                text_color=Palette.TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", pady=(2, 0))
        return header

    def make_scroll_body(self) -> ctk.CTkScrollableFrame:
        """Create and pack a scrollable body region; returns it."""
        body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=PADDING * 2, pady=(0, PADDING))
        return body

    def notify(self, message: str, level: str = "info") -> None:
        """Convenience wrapper around the host toast callback."""
        self.context.notify(message, level)
