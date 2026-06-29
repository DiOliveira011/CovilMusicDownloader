"""Tests for the favorites repository."""

from __future__ import annotations

from covil.config.paths import AppPaths
from covil.core.models import FavoriteEntry
from covil.database.connection import Database
from covil.database.repositories import FavoritesRepository


def _fav(title: str, artist: str = "Artist") -> FavoriteEntry:
    return FavoriteEntry(title=title, artist=artist, file_path=f"/m/{title}.mp3")


def test_add_is_idempotent(app_paths: AppPaths) -> None:
    db = Database(app_paths.database_file)
    repo = FavoritesRepository(db)

    first = repo.add(_fav("Song"))
    second = repo.add(_fav("Song"))  # same key -> ignored
    assert first == second
    assert len(repo.list_all()) == 1
    assert repo.is_favorite("Song", "Artist")
    db.close()


def test_keys_and_remove(app_paths: AppPaths) -> None:
    db = Database(app_paths.database_file)
    repo = FavoritesRepository(db)
    repo.add(_fav("A"))
    repo.add(_fav("B"))

    assert repo.keys() == {("A", "Artist"), ("B", "Artist")}

    repo.remove_by_key("A", "Artist")
    assert not repo.is_favorite("A", "Artist")
    assert repo.keys() == {("B", "Artist")}

    entry = repo.list_all()[0]
    assert entry.id is not None
    repo.remove(entry.id)
    assert repo.list_all() == []
    db.close()
