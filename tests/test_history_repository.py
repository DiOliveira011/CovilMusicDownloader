"""Tests for the SQLite history repository."""

from __future__ import annotations

from covil.config.paths import AppPaths
from covil.core.enums import AudioFormat, SourceType
from covil.core.models import HistoryEntry
from covil.database.connection import Database
from covil.database.repositories import HistoryRepository


def _entry(title: str) -> HistoryEntry:
    return HistoryEntry(
        title=title,
        artist="Artist",
        source="YouTube",
        source_type=SourceType.YOUTUBE_VIDEO,
        audio_format=AudioFormat.MP3,
        file_path=f"/music/{title}.mp3",
    )


def test_add_and_list(app_paths: AppPaths) -> None:
    db = Database(app_paths.database_file)
    repo = HistoryRepository(db)

    new_id = repo.add(_entry("Song One"))
    assert new_id > 0
    assert repo.count() == 1

    entries = repo.list_recent()
    assert entries[0].title == "Song One"
    assert entries[0].audio_format is AudioFormat.MP3
    db.close()


def test_search_and_clear(app_paths: AppPaths) -> None:
    db = Database(app_paths.database_file)
    repo = HistoryRepository(db)
    repo.add(_entry("Hello World"))
    repo.add(_entry("Another Tune"))

    assert len(repo.search("hello")) == 1
    assert len(repo.search("tune")) == 1
    assert len(repo.search("zzz")) == 0

    repo.clear()
    assert repo.count() == 0
    db.close()
