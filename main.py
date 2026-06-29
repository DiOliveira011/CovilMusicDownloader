"""Covil Music Downloader - application entry point.

This thin launcher keeps the repository root importable when running the
application directly from source (``python main.py``) as well as from a
PyInstaller bundle. All real bootstrapping lives in :mod:`covil.app`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _bootstrap_path() -> None:
    """Ensure the ``src`` directory is importable when run from source."""
    src_dir = Path(__file__).resolve().parent / "src"
    if src_dir.is_dir():
        sys.path.insert(0, str(src_dir))


def main() -> int:
    """Launch the Covil Music Downloader desktop application."""
    _bootstrap_path()

    # Imported lazily so that the path bootstrap above runs first.
    from covil.app import main as run_app

    return run_app()


if __name__ == "__main__":
    # On Windows, freeze support keeps multiprocessing/PyInstaller well-behaved.
    if os.name == "nt":
        import multiprocessing

        multiprocessing.freeze_support()
    raise SystemExit(main())
