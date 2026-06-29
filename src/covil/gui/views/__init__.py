"""Application views (one per sidebar section)."""

from __future__ import annotations

from covil.gui.views.about_view import AboutView
from covil.gui.views.base_view import BaseView
from covil.gui.views.downloads_view import DownloadsView
from covil.gui.views.favorites_view import FavoritesView
from covil.gui.views.history_view import HistoryView
from covil.gui.views.home_view import HomeView
from covil.gui.views.library_view import LibraryView
from covil.gui.views.search_view import SearchView
from covil.gui.views.settings_view import SettingsView
from covil.gui.views.spotify_view import SpotifyView

__all__ = [
    "AboutView",
    "BaseView",
    "DownloadsView",
    "FavoritesView",
    "HistoryView",
    "HomeView",
    "LibraryView",
    "SearchView",
    "SettingsView",
    "SpotifyView",
]
