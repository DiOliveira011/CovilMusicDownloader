"""Pure functions that turn raw values into human-readable strings.

Kept free of side effects so they are trivially unit-testable and reusable by
both the services and the UI.
"""

from __future__ import annotations

import re

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_WHITESPACE = re.compile(r"\s+")
_RESERVED_WINDOWS_NAMES = {
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
}


def format_bytes(num_bytes: float | None) -> str:
    """Format a byte count as a binary-prefixed string, e.g. ``"4.2 MB"``."""
    if not num_bytes or num_bytes < 0:
        return "0 B"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{int(size)} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"


def format_speed(bytes_per_second: float | None) -> str:
    """Format a transfer rate, e.g. ``"1.2 MB/s"``."""
    if not bytes_per_second or bytes_per_second <= 0:
        return "—"
    return f"{format_bytes(bytes_per_second)}/s"


def format_duration(seconds: float | None) -> str:
    """Format a duration as ``H:MM:SS`` or ``M:SS``."""
    if seconds is None or seconds < 0:
        return "--:--"
    total = int(round(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def format_eta(seconds: float | None) -> str:
    """Format an estimated time remaining, e.g. ``"ETA 03:12"``."""
    if seconds is None or seconds < 0:
        return "ETA --:--"
    return f"ETA {format_duration(seconds)}"


def format_percent(fraction: float | None) -> str:
    """Format a fraction in ``[0, 1]`` as a percentage string."""
    if fraction is None:
        return "0%"
    return f"{max(0.0, min(fraction, 1.0)) * 100:.0f}%"


def format_count(count: int, singular: str, plural: str | None = None) -> str:
    """Pluralise a count, e.g. ``format_count(1, "track") -> "1 track"``."""
    label = singular if count == 1 else (plural or f"{singular}s")
    return f"{count} {label}"


def truncate(text: str, max_length: int, ellipsis: str = "…") -> str:
    """Truncate ``text`` to ``max_length`` characters, appending an ellipsis."""
    if len(text) <= max_length:
        return text
    if max_length <= len(ellipsis):
        return text[:max_length]
    return text[: max_length - len(ellipsis)].rstrip() + ellipsis


def sanitize_filename(name: str, *, max_length: int = 180, fallback: str = "untitled") -> str:
    """Make ``name`` safe to use as a file or folder name on Windows.

    Removes illegal characters, collapses whitespace, trims trailing dots/spaces
    and avoids reserved device names.
    """
    cleaned = _INVALID_FILENAME_CHARS.sub("", name)
    cleaned = _WHITESPACE.sub(" ", cleaned).strip()
    cleaned = cleaned.strip(". ")
    if cleaned.upper() in _RESERVED_WINDOWS_NAMES:
        cleaned = f"_{cleaned}"
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length].rstrip(". ")
    return cleaned or fallback
