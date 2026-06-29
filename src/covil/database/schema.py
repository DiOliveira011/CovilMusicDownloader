"""Embedded SQL schema.

Stored as a Python constant (rather than a loose ``.sql`` file) so it bundles
cleanly with PyInstaller and is guaranteed to ship with the application. The
schema is idempotent: every statement uses ``IF NOT EXISTS``.
"""

from __future__ import annotations

from typing import Final

#: Current user_version of the schema. Bump when adding migrations.
SCHEMA_VERSION: Final[int] = 1

SCHEMA_SQL: Final[str] = """
CREATE TABLE IF NOT EXISTS history (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    title             TEXT    NOT NULL,
    artist            TEXT    NOT NULL DEFAULT 'Unknown Artist',
    source            TEXT    NOT NULL,
    source_url        TEXT,
    source_type       TEXT    NOT NULL DEFAULT 'unknown',
    audio_format      TEXT    NOT NULL DEFAULT 'mp3',
    file_path         TEXT    NOT NULL,
    file_size_bytes   INTEGER,
    duration_seconds  REAL,
    downloaded_at     TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_history_downloaded_at
    ON history (downloaded_at DESC);

CREATE INDEX IF NOT EXISTS idx_history_artist
    ON history (artist);

CREATE TABLE IF NOT EXISTS favorites (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    artist      TEXT    NOT NULL DEFAULT 'Unknown Artist',
    source_url  TEXT,
    file_path   TEXT,
    created_at  TEXT    NOT NULL,
    UNIQUE (title, artist)
);
"""
