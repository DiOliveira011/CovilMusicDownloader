"""Spotify integration: Web API client and YouTube resolver."""

from __future__ import annotations

from covil.services.spotify.client import SpotifyClient
from covil.services.spotify.resolver import SpotifyResolver

__all__ = ["SpotifyClient", "SpotifyResolver"]
