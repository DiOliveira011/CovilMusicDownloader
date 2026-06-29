"""Persistence layer: SQLite connection and repositories.

The UI never imports from here directly — it goes through services, which use
these repositories. Keeping SQL in one place keeps the rest of the app clean.
"""

from __future__ import annotations

from covil.database.connection import Database, get_database
from covil.database.repositories import FavoritesRepository, HistoryRepository

__all__ = ["Database", "get_database", "FavoritesRepository", "HistoryRepository"]
