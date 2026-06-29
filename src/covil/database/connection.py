"""Thread-safe SQLite connection wrapper.

A single shared connection guarded by a re-entrant lock. SQLite handles our
modest write volume comfortably and this keeps the model simple while remaining
safe to call from worker threads in the download queue.
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from covil.core.exceptions import DatabaseError
from covil.database.schema import SCHEMA_SQL, SCHEMA_VERSION
from covil.utils.logger import get_logger

_log = get_logger("database")


class Database:
    """Owns the SQLite connection and applies the schema on construction."""

    def __init__(self, db_path: Path | str) -> None:
        self._path = Path(db_path)
        self._lock = threading.RLock()
        self._path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._conn = sqlite3.connect(
                str(self._path),
                check_same_thread=False,
                timeout=15.0,
            )
        except sqlite3.Error as exc:  # pragma: no cover - environment specific
            raise DatabaseError(f"Could not open database: {exc}") from exc

        self._conn.row_factory = sqlite3.Row
        self._configure()
        self._apply_schema()

    # -- Setup --------------------------------------------------------------
    def _configure(self) -> None:
        with self._lock:
            self._conn.execute("PRAGMA journal_mode = WAL;")
            self._conn.execute("PRAGMA foreign_keys = ON;")
            self._conn.execute("PRAGMA synchronous = NORMAL;")

    def _apply_schema(self) -> None:
        with self._lock:
            self._conn.executescript(SCHEMA_SQL)
            self._conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION};")
            self._conn.commit()
        _log.debug("Database ready at %s (schema v%d)", self._path, SCHEMA_VERSION)

    # -- Query helpers ------------------------------------------------------
    @contextmanager
    def cursor(self) -> Iterator[sqlite3.Cursor]:
        """Yield a cursor inside a committed transaction.

        Rolls back automatically if the body raises.
        """
        with self._lock:
            cur = self._conn.cursor()
            try:
                yield cur
                self._conn.commit()
            except sqlite3.Error as exc:
                self._conn.rollback()
                raise DatabaseError(str(exc)) from exc
            finally:
                cur.close()

    def execute(self, sql: str, params: Iterable[Any] = ()) -> int:
        """Execute a write statement and return ``lastrowid``."""
        with self.cursor() as cur:
            cur.execute(sql, tuple(params))
            return int(cur.lastrowid or 0)

    def query(self, sql: str, params: Iterable[Any] = ()) -> list[sqlite3.Row]:
        """Execute a read query and return all rows."""
        with self._lock:
            try:
                cur = self._conn.execute(sql, tuple(params))
                rows = cur.fetchall()
                cur.close()
                return rows
            except sqlite3.Error as exc:
                raise DatabaseError(str(exc)) from exc

    def query_one(self, sql: str, params: Iterable[Any] = ()) -> sqlite3.Row | None:
        """Execute a read query and return the first row, if any."""
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def close(self) -> None:
        """Close the underlying connection."""
        with self._lock:
            try:
                self._conn.close()
            except sqlite3.Error:  # pragma: no cover
                pass


# --- Module-level singleton ------------------------------------------------
_database: Database | None = None
_db_lock = threading.Lock()


def get_database(db_path: Path | str | None = None) -> Database:
    """Return the process-wide :class:`Database` (lazily created)."""
    global _database
    if _database is None:
        with _db_lock:
            if _database is None:
                if db_path is None:
                    from covil.config.paths import get_paths

                    db_path = get_paths().database_file
                _database = Database(db_path)
    return _database
