"""Scan the downloads folder and build a browsable library.

Reads tags with Mutagen where available and falls back to filename/path
heuristics, so the library is useful even for untagged files.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from covil.core.enums import AudioFormat
from covil.core.models import LibraryItem
from covil.utils.logger import get_logger

_log = get_logger("services.library.scanner")

_SUPPORTED_SUFFIXES = {".mp3", ".flac", ".wav"}


class LibraryScanner:
    """Walks a directory tree and produces :class:`LibraryItem` records."""

    def scan(self, root: str | Path) -> list[LibraryItem]:
        """Return all supported audio files under ``root`` as library items."""
        base = Path(root)
        if not base.is_dir():
            return []
        items = [self._read(path) for path in self._iter_audio(base)]
        items.sort(key=lambda i: (i.artist.lower(), (i.album or "").lower(), i.track_number or 0))
        return items

    def _iter_audio(self, base: Path) -> Iterator[Path]:
        for path in base.rglob("*"):
            if path.is_file() and path.suffix.lower() in _SUPPORTED_SUFFIXES:
                yield path

    def _read(self, path: Path) -> LibraryItem:
        audio_format = AudioFormat.from_value(path.suffix.lstrip("."), AudioFormat.MP3)
        size = _safe_size(path)
        item = LibraryItem(
            path=str(path),
            title=path.stem,
            audio_format=audio_format,
            size_bytes=size,
        )
        self._enrich_with_tags(path, item)
        return item

    def _enrich_with_tags(self, path: Path, item: LibraryItem) -> None:
        try:
            from mutagen import File as MutagenFile

            audio = MutagenFile(path, easy=True)
        except Exception as exc:  # noqa: BLE001 - tags are best-effort
            _log.debug("Could not read tags for %s: %s", path.name, exc)
            return
        if audio is None:
            return

        tags = getattr(audio, "tags", None) or {}
        item.title = _first(tags, "title") or item.title
        item.artist = _first(tags, "artist") or item.artist
        item.album = _first(tags, "album") or item.album
        item.track_number = _parse_track_number(_first(tags, "tracknumber"))
        item.year = _parse_year(_first(tags, "date"))

        info = getattr(audio, "info", None)
        if info is not None and getattr(info, "length", None):
            item.duration_seconds = float(info.length)
        item.has_cover = _has_cover(path)


def _first(tags: object, key: str) -> str | None:
    try:
        value = tags.get(key)  # type: ignore[union-attr]
    except AttributeError:
        return None
    if not value:
        return None
    if isinstance(value, list):
        return str(value[0]) if value else None
    return str(value)


def _parse_track_number(value: str | None) -> int | None:
    if not value:
        return None
    head = value.split("/")[0].strip()
    try:
        return int(head)
    except ValueError:
        return None


def _parse_year(value: str | None) -> int | None:
    if not value:
        return None
    try:
        return int(str(value)[:4])
    except ValueError:
        return None


def _safe_size(path: Path) -> int | None:
    try:
        return path.stat().st_size
    except OSError:
        return None


def _has_cover(path: Path) -> bool:
    try:
        from mutagen import File as MutagenFile

        audio = MutagenFile(path)
    except Exception:  # noqa: BLE001
        return False
    if audio is None:
        return False
    if audio.get("APIC:") or audio.get("APIC:Cover"):
        return True
    return bool(getattr(audio, "pictures", None))
