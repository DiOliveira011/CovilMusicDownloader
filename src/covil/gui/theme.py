"""The "Orc" visual theme.

A dark palette of deep greens, black and grey inspired by Spotify, Steam and
Discord. Colours are exposed via :class:`Palette` for custom widgets, and the
CustomTkinter default theme is patched so stock widgets match without a fragile
external JSON theme file.
"""

from __future__ import annotations

from typing import Final

import customtkinter as ctk

#: Preferred UI font family, with graceful fallbacks handled by Tk.
FONT_FAMILY: Final[str] = "Segoe UI"
FONT_FAMILY_MONO: Final[str] = "Cascadia Code"


class Palette:
    """The Orc colour palette. All values are hex strings."""

    # Backgrounds
    BG: Final[str] = "#0A0E0A"          # window background (near-black green)
    SIDEBAR: Final[str] = "#0E130D"     # sidebar background
    SURFACE: Final[str] = "#141A12"     # cards / panels
    SURFACE_ALT: Final[str] = "#1C2419"  # inputs / hover surfaces
    SURFACE_HOVER: Final[str] = "#222C1E"
    BORDER: Final[str] = "#28331F"

    # Brand greens
    PRIMARY: Final[str] = "#3E9E4E"
    PRIMARY_HOVER: Final[str] = "#327E3F"
    PRIMARY_ACTIVE: Final[str] = "#296A33"
    ACCENT: Final[str] = "#6FCF53"

    # Text
    TEXT: Final[str] = "#E7EFE4"
    TEXT_MUTED: Final[str] = "#9DB29A"
    TEXT_FAINT: Final[str] = "#6E7F6B"
    TEXT_ON_PRIMARY: Final[str] = "#08120A"

    # Status
    SUCCESS: Final[str] = "#54C16A"
    WARNING: Final[str] = "#E0A436"
    ERROR: Final[str] = "#E15B5B"
    INFO: Final[str] = "#4FA3E0"


class Fonts:
    """Font tuples used across the UI (Tk accepts ``(family, size, style)``)."""

    DISPLAY = (FONT_FAMILY, 26, "bold")
    TITLE = (FONT_FAMILY, 20, "bold")
    HEADING = (FONT_FAMILY, 16, "bold")
    SUBHEADING = (FONT_FAMILY, 14, "bold")
    BODY = (FONT_FAMILY, 13)
    BODY_BOLD = (FONT_FAMILY, 13, "bold")
    SMALL = (FONT_FAMILY, 12)
    CAPTION = (FONT_FAMILY, 11)
    NAV = (FONT_FAMILY, 14)


# Common geometry constants for a consistent layout.
CORNER_RADIUS: Final[int] = 10
PADDING: Final[int] = 16
SIDEBAR_WIDTH: Final[int] = 230


def apply_theme() -> None:
    """Configure CustomTkinter globals to render the Orc theme."""
    ctk.set_appearance_mode("dark")
    try:
        ctk.set_default_color_theme("green")
    except Exception:  # noqa: BLE001 - keep going with whatever default exists
        pass
    _patch_theme_manager()


def _patch_theme_manager() -> None:
    """Override CustomTkinter's theme dict to match the Orc palette.

    Each override is applied defensively so a CustomTkinter version that renames
    keys cannot crash startup.
    """
    theme = ctk.ThemeManager.theme

    overrides: dict[str, dict[str, object]] = {
        "CTk": {"fg_color": [Palette.BG, Palette.BG]},
        "CTkToplevel": {"fg_color": [Palette.BG, Palette.BG]},
        "CTkFrame": {
            "fg_color": [Palette.SURFACE, Palette.SURFACE],
            "top_fg_color": [Palette.SURFACE_ALT, Palette.SURFACE_ALT],
            "border_color": [Palette.BORDER, Palette.BORDER],
        },
        "CTkButton": {
            "fg_color": [Palette.PRIMARY, Palette.PRIMARY],
            "hover_color": [Palette.PRIMARY_HOVER, Palette.PRIMARY_HOVER],
            "text_color": [Palette.TEXT_ON_PRIMARY, Palette.TEXT_ON_PRIMARY],
            "text_color_disabled": [Palette.TEXT_FAINT, Palette.TEXT_FAINT],
        },
        "CTkLabel": {"text_color": [Palette.TEXT, Palette.TEXT]},
        "CTkEntry": {
            "fg_color": [Palette.SURFACE_ALT, Palette.SURFACE_ALT],
            "border_color": [Palette.BORDER, Palette.BORDER],
            "text_color": [Palette.TEXT, Palette.TEXT],
            "placeholder_text_color": [Palette.TEXT_FAINT, Palette.TEXT_FAINT],
        },
        "CTkOptionMenu": {
            "fg_color": [Palette.SURFACE_ALT, Palette.SURFACE_ALT],
            "button_color": [Palette.PRIMARY, Palette.PRIMARY],
            "button_hover_color": [Palette.PRIMARY_HOVER, Palette.PRIMARY_HOVER],
            "text_color": [Palette.TEXT, Palette.TEXT],
        },
        "CTkComboBox": {
            "fg_color": [Palette.SURFACE_ALT, Palette.SURFACE_ALT],
            "border_color": [Palette.BORDER, Palette.BORDER],
            "button_color": [Palette.PRIMARY, Palette.PRIMARY],
            "button_hover_color": [Palette.PRIMARY_HOVER, Palette.PRIMARY_HOVER],
            "text_color": [Palette.TEXT, Palette.TEXT],
        },
        "CTkProgressBar": {
            "fg_color": [Palette.SURFACE_ALT, Palette.SURFACE_ALT],
            "progress_color": [Palette.PRIMARY, Palette.PRIMARY],
        },
        "CTkScrollbar": {
            "fg_color": "transparent",
            "button_color": [Palette.SURFACE_HOVER, Palette.SURFACE_HOVER],
            "button_hover_color": [Palette.BORDER, Palette.BORDER],
        },
        "CTkSegmentedButton": {
            "fg_color": [Palette.SURFACE, Palette.SURFACE],
            "selected_color": [Palette.PRIMARY, Palette.PRIMARY],
            "selected_hover_color": [Palette.PRIMARY_HOVER, Palette.PRIMARY_HOVER],
            "unselected_color": [Palette.SURFACE_ALT, Palette.SURFACE_ALT],
            "unselected_hover_color": [Palette.SURFACE_HOVER, Palette.SURFACE_HOVER],
            "text_color": [Palette.TEXT, Palette.TEXT],
        },
        "CTkSwitch": {
            "progress_color": [Palette.PRIMARY, Palette.PRIMARY],
            "button_color": [Palette.TEXT, Palette.TEXT],
            "fg_color": [Palette.SURFACE_HOVER, Palette.SURFACE_HOVER],
        },
        "CTkCheckBox": {
            "fg_color": [Palette.PRIMARY, Palette.PRIMARY],
            "hover_color": [Palette.PRIMARY_HOVER, Palette.PRIMARY_HOVER],
            "border_color": [Palette.BORDER, Palette.BORDER],
        },
    }

    for widget, values in overrides.items():
        section = theme.get(widget)
        if not isinstance(section, dict):
            continue
        for key, value in values.items():
            if key in section:
                section[key] = value
