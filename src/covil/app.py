"""Application bootstrap: wire everything together and start the UI."""

from __future__ import annotations

import logging
import sys

from covil.config.constants import APP_NAME, APP_VERSION
from covil.config.paths import get_paths
from covil.config.settings import get_settings_manager
from covil.utils.logger import get_logger, setup_logging


def _show_fatal_error(message: str) -> None:
    """Best-effort error dialog when the app cannot start."""
    try:
        import tkinter.messagebox as messagebox
        from tkinter import Tk

        root = Tk()
        root.withdraw()
        messagebox.showerror(f"{APP_NAME} — Startup error", message)
        root.destroy()
    except Exception:  # noqa: BLE001 - fall back to stderr
        print(f"[{APP_NAME}] Startup error: {message}", file=sys.stderr)


def main() -> int:
    """Compose the application and run the main loop.

    Returns:
        Process exit code (0 on clean exit).
    """
    # Make sure the Tk runtime is resolvable before any tkinter import.
    from covil.runtime import ensure_tk_runtime

    ensure_tk_runtime()

    paths = get_paths()
    paths.ensure_writable_dirs()
    setup_logging(level=logging.INFO)
    log = get_logger("app")
    log.info("Starting %s v%s", APP_NAME, APP_VERSION)

    # Verify the heavy UI dependency early to give a clear message.
    try:
        import customtkinter  # noqa: F401
    except ImportError:
        message = (
            "CustomTkinter is not installed.\n\n"
            "Install dependencies with:\n    pip install -r requirements.txt"
        )
        log.error(message)
        _show_fatal_error(message)
        return 1

    try:
        from covil.controller import AppController
        from covil.database.connection import get_database
        from covil.database.repositories import FavoritesRepository, HistoryRepository
        from covil.gui.main_window import MainWindow
        from covil.gui.theme import apply_theme

        settings_manager = get_settings_manager()
        database = get_database(paths.database_file)
        history = HistoryRepository(database)
        favorites = FavoritesRepository(database)

        controller = AppController(settings_manager, history, favorites)

        apply_theme()
        from customtkinter import set_appearance_mode

        set_appearance_mode(settings_manager.current.theme_mode.value)

        window = MainWindow(controller)
        if not controller.ffmpeg_available():
            window.after(
                700,
                lambda: window._notify(  # noqa: SLF001 - intentional UX nudge
                    "FFmpeg not found. Set its path in Settings to enable downloads.",
                    "warning",
                ),
            )
        window.mainloop()
        log.info("Exited cleanly")
        return 0
    except Exception as exc:  # noqa: BLE001 - last-resort guard
        log.exception("Fatal error during startup")
        _show_fatal_error(str(exc))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
