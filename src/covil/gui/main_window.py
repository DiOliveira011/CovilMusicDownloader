"""The main application window: sidebar + routed content area + player bar."""

from __future__ import annotations

import os

import customtkinter as ctk

from covil.config.constants import APP_NAME
from covil.controller import AppController
from covil.core.exceptions import PlaybackError
from covil.gui.async_runner import TaskRunner
from covil.gui.components.image_loader import ImageLoader
from covil.gui.components.player_bar import PlayerBar
from covil.gui.components.sidebar import NavItem, Sidebar
from covil.gui.components.toast import Toaster
from covil.gui.theme import Palette
from covil.gui.ui_context import UIContext
from covil.gui.views import (
    AboutView,
    DownloadsView,
    FavoritesView,
    HistoryView,
    HomeView,
    LibraryView,
    SearchView,
    SettingsView,
    SpotifyView,
)
from covil.gui.views.base_view import BaseView
from covil.services.player import PlayerService
from covil.services.updater import UpdateInfo
from covil.utils.logger import get_logger

_log = get_logger("gui.main")

_NAV_ITEMS = [
    NavItem("home", "Home", "🏠"),
    NavItem("search", "Search", "🔍"),
    NavItem("downloads", "Downloads", "⬇"),
    NavItem("history", "History", "🕓"),
    NavItem("library", "Library", "📚"),
    NavItem("favorites", "Favorites", "⭐"),
    NavItem("spotify", "Spotify", "🟢"),
    NavItem("settings", "Settings", "⚙"),
    NavItem("about", "About", "ℹ"),
]

_VIEW_CLASSES: list[type[BaseView]] = [
    HomeView,
    SearchView,
    DownloadsView,
    HistoryView,
    LibraryView,
    FavoritesView,
    SpotifyView,
    SettingsView,
    AboutView,
]


class MainWindow(ctk.CTk):
    """Top-level window hosting the sidebar, swappable views and player bar."""

    def __init__(self, controller: AppController) -> None:
        super().__init__()
        self._controller = controller

        self.title(APP_NAME)
        self.geometry("1120x740")
        self.minsize(960, 620)
        self.configure(fg_color=Palette.BG)

        # Shared UI services.
        self._runner = TaskRunner(self)
        self._images = ImageLoader(self._runner, _cache_dir())
        self._toaster = Toaster(self)
        self._player = PlayerService()
        self._player_bar: PlayerBar | None = None
        self._context = UIContext(
            controller=controller,
            runner=self._runner,
            images=self._images,
            notify=self._notify,
            navigate=self.navigate,
            play=self._play,
        )

        self._views: dict[str, BaseView] = {}
        self._current: BaseView | None = None

        self._build_layout()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._sidebar.select("home")
        self.after(1500, self._maybe_check_updates)

    # -- Layout -------------------------------------------------------------
    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._sidebar = Sidebar(self, _NAV_ITEMS, on_select=self.navigate)
        self._sidebar.grid(row=0, column=0, sticky="nsw")

        self._content = ctk.CTkFrame(self, fg_color=Palette.BG, corner_radius=0)
        self._content.grid(row=0, column=1, sticky="nsew")
        self._content.grid_rowconfigure(0, weight=1)
        self._content.grid_columnconfigure(0, weight=1)

        for view_cls in _VIEW_CLASSES:
            view = view_cls(self._content, self._context)
            view.grid(row=0, column=0, sticky="nsew")
            view.grid_remove()
            self._views[view_cls.key] = view

        # A persistent bottom player bar (only if audio playback is available).
        if self._player.available:
            self._player_bar = PlayerBar(self, self._player)
            self._player_bar.grid(row=1, column=0, columnspan=2, sticky="ew")

    # -- Routing ------------------------------------------------------------
    def navigate(self, key: str) -> None:
        """Show the view registered under ``key``."""
        view = self._views.get(key)
        if view is None or view is self._current:
            self._sidebar.select(key)
            return
        if self._current is not None:
            self._current.grid_remove()
        view.ensure_built()
        view.grid()
        view.on_show()
        self._current = view
        self._sidebar.select(key)

    # -- Playback -----------------------------------------------------------
    def _play(self, path: str, title: str) -> None:
        if not path:
            self._notify("This track has no file to play.", "warning")
            return
        if self._player_bar is not None:
            try:
                self._player_bar.play(path, title)
                return
            except PlaybackError:
                pass  # fall through to the system player
        self._play_externally(path)

    def _play_externally(self, path: str) -> None:
        try:
            os.startfile(path)  # type: ignore[attr-defined]
        except (OSError, AttributeError):
            self._notify("Could not play this file.", "error")

    # -- Notifications ------------------------------------------------------
    def _notify(self, message: str, level: str = "info") -> None:
        self._toaster.show(message, level)

    # -- Updates ------------------------------------------------------------
    def _maybe_check_updates(self) -> None:
        if not self._controller.settings.check_updates:
            return
        self._runner.run(
            self._controller.check_for_updates,
            on_success=self._on_startup_update,
            on_error=lambda _e: None,
        )

    def _on_startup_update(self, info: UpdateInfo | None) -> None:
        if info is not None:
            self._notify(
                f"Update available: v{info.version}. See the About tab.", "info"
            )

    # -- Lifecycle ----------------------------------------------------------
    def _on_close(self) -> None:
        _log.info("Shutting down")
        try:
            if self._player_bar is not None:
                self._player_bar.shutdown()
            else:
                self._player.shutdown()
            self._controller.shutdown()
            self._runner.shutdown()
        finally:
            self.destroy()


def _cache_dir():
    """Resolve the image cache directory lazily to avoid import cycles."""
    from covil.config.paths import get_paths

    return get_paths().cache_dir
