"""Repositories: the only place that maps domain models to/from SQL rows."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from covil.core.enums import AudioFormat, SourceType
from covil.core.models import FavoriteEntry, HistoryEntry
from covil.database.connection import Database


class HistoryRepository:
    """CRUD access to the download ``history`` table."""

    def __init__(self, database: Database) -> None:
        self._db = database

    # -- Writes -------------------------------------------------------------
    def add(self, entry: HistoryEntry) -> int:
        """Insert a history record and return its new id."""
        row_id = self._db.execute(
            """
            INSERT INTO history (
                title, artist, source, source_url, source_type,
                audio_format, file_path, file_size_bytes,
                duration_seconds, downloaded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.title,
                entry.artist,
                entry.source,
                entry.source_url,
                entry.source_type.value,
                entry.audio_format.value,
                entry.file_path,
                entry.file_size_bytes,
                entry.duration_seconds,
                entry.downloaded_at.isoformat(),
            ),
        )
        entry.id = row_id
        return row_id

    # -- Reads --------------------------------------------------------------
    def list_recent(self, limit: int = 200, offset: int = 0) -> list[HistoryEntry]:
        """Return the most recent history entries, newest first."""
        rows = self._db.query(
            """
            SELECT * FROM history
            ORDER BY downloaded_at DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )
        return [self._row_to_entry(row) for row in rows]

    def search(self, term: str, limit: int = 200) -> list[HistoryEntry]:
        """Search history by title or artist (case-insensitive)."""
        like = f"%{term.strip()}%"
        rows = self._db.query(
            """
            SELECT * FROM history
            WHERE title LIKE ? COLLATE NOCASE
               OR artist LIKE ? COLLATE NOCASE
            ORDER BY downloaded_at DESC
            LIMIT ?
            """,
            (like, like, limit),
        )
        return [self._row_to_entry(row) for row in rows]

    def count(self) -> int:
        """Total number of history records."""
        row = self._db.query_one("SELECT COUNT(*) AS n FROM history")
        return int(row["n"]) if row else 0

    # -- Deletes ------------------------------------------------------------
    def delete(self, entry_id: int) -> None:
        """Delete a single history record."""
        self._db.execute("DELETE FROM history WHERE id = ?", (entry_id,))

    def clear(self) -> None:
        """Remove all history records."""
        self._db.execute("DELETE FROM history")

    # -- Mapping ------------------------------------------------------------
    @staticmethod
    def _row_to_entry(row: sqlite3.Row) -> HistoryEntry:
        return HistoryEntry(
            id=row["id"],
            title=row["title"],
            artist=row["artist"],
            source=row["source"],
            source_url=row["source_url"],
            source_type=_safe_source_type(row["source_type"]),
            audio_format=AudioFormat.from_value(row["audio_format"], AudioFormat.MP3),
            file_path=row["file_path"],
            file_size_bytes=row["file_size_bytes"],
            duration_seconds=row["duration_seconds"],
            downloaded_at=_parse_dt(row["downloaded_at"]),
        )


class FavoritesRepository:
    """CRUD access to the ``favorites`` table (keyed by title + artist)."""

    def __init__(self, database: Database) -> None:
        self._db = database

    def add(self, entry: FavoriteEntry) -> int:
        """Insert a favourite, ignoring duplicates; returns its id."""
        self._db.execute(
            """
            INSERT OR IGNORE INTO favorites (title, artist, source_url, file_path, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                entry.title,
                entry.artist,
                entry.source_url,
                entry.file_path,
                entry.created_at.isoformat(),
            ),
        )
        row = self._db.query_one(
            "SELECT id FROM favorites WHERE title = ? AND artist = ?",
            (entry.title, entry.artist),
        )
        entry.id = int(row["id"]) if row else None
        return entry.id or 0

    def remove(self, entry_id: int) -> None:
        self._db.execute("DELETE FROM favorites WHERE id = ?", (entry_id,))

    def remove_by_key(self, title: str, artist: str) -> None:
        self._db.execute(
            "DELETE FROM favorites WHERE title = ? AND artist = ?", (title, artist)
        )

    def is_favorite(self, title: str, artist: str) -> bool:
        row = self._db.query_one(
            "SELECT 1 FROM favorites WHERE title = ? AND artist = ?", (title, artist)
        )
        return row is not None

    def keys(self) -> set[tuple[str, str]]:
        """Return the set of ``(title, artist)`` identities currently favourited."""
        rows = self._db.query("SELECT title, artist FROM favorites")
        return {(row["title"], row["artist"]) for row in rows}

    def list_all(self) -> list[FavoriteEntry]:
        rows = self._db.query("SELECT * FROM favorites ORDER BY created_at DESC")
        return [
            FavoriteEntry(
                id=row["id"],
                title=row["title"],
                artist=row["artist"],
                source_url=row["source_url"],
                file_path=row["file_path"],
                created_at=_parse_dt(row["created_at"]),
            )
            for row in rows
        ]


def _safe_source_type(value: str | None) -> SourceType:
    try:
        return SourceType(value or "unknown")
    except ValueError:
        return SourceType.UNKNOWN


def _parse_dt(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return datetime.now()
