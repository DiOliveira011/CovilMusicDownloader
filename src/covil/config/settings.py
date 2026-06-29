"""User-configurable settings persisted as JSON.

:class:`Settings` is a plain, fully typed dataclass. :class:`SettingsManager`
owns loading, validating, saving (atomically) and notifying listeners when
values change. The UI talks only to the manager — never to the file directly.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from covil.config.constants import (
    DEFAULT_AUDIO_QUALITY_KBPS,
    DEFAULT_MAX_CONCURRENT_DOWNLOADS,
    MAX_ALLOWED_CONCURRENT_DOWNLOADS,
)
from covil.config.paths import AppPaths, get_paths
from covil.core.enums import AudioFormat, Language, ThemeMode

SettingsListener = Callable[["Settings"], None]


@dataclass(frozen=True, slots=True)
class Settings:
    """Immutable snapshot of all user preferences.

    Being frozen makes settings safe to share across threads; updates produce a
    new instance via :meth:`SettingsManager.update`.
    """

    download_directory: str
    audio_format: AudioFormat = AudioFormat.MP3
    audio_quality_kbps: int = DEFAULT_AUDIO_QUALITY_KBPS
    max_concurrent_downloads: int = DEFAULT_MAX_CONCURRENT_DOWNLOADS
    theme_mode: ThemeMode = ThemeMode.DARK
    color_theme: str = "orc"
    language: Language = Language.EN
    embed_metadata: bool = True
    embed_thumbnail: bool = True
    create_collection_subfolders: bool = True
    check_updates: bool = True
    ffmpeg_path: str | None = None
    spotify_client_id: str = ""
    spotify_client_secret: str = ""

    # -- Serialisation ------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        """Convert to a JSON-serialisable dictionary."""
        return {
            "download_directory": self.download_directory,
            "audio_format": self.audio_format.value,
            "audio_quality_kbps": self.audio_quality_kbps,
            "max_concurrent_downloads": self.max_concurrent_downloads,
            "theme_mode": self.theme_mode.value,
            "color_theme": self.color_theme,
            "language": self.language.value,
            "embed_metadata": self.embed_metadata,
            "embed_thumbnail": self.embed_thumbnail,
            "create_collection_subfolders": self.create_collection_subfolders,
            "check_updates": self.check_updates,
            "ffmpeg_path": self.ffmpeg_path,
            "spotify_client_id": self.spotify_client_id,
            "spotify_client_secret": self.spotify_client_secret,
        }

    @classmethod
    def defaults(cls, paths: AppPaths) -> Settings:
        """Build a default settings instance for the given paths."""
        return cls(download_directory=str(paths.default_downloads_dir))

    @classmethod
    def from_dict(cls, data: dict[str, Any], paths: AppPaths) -> Settings:
        """Build a validated instance, ignoring unknown/invalid values."""
        base = cls.defaults(paths)
        if not isinstance(data, dict):
            return base

        download_directory = str(
            data.get("download_directory") or base.download_directory
        )
        quality = _coerce_int(
            data.get("audio_quality_kbps"), base.audio_quality_kbps
        )
        concurrency = _clamp(
            _coerce_int(
                data.get("max_concurrent_downloads"),
                base.max_concurrent_downloads,
            ),
            1,
            MAX_ALLOWED_CONCURRENT_DOWNLOADS,
        )
        ffmpeg_path = data.get("ffmpeg_path")
        return cls(
            download_directory=download_directory,
            audio_format=AudioFormat.from_value(
                str(data.get("audio_format", "")), base.audio_format
            ),
            audio_quality_kbps=quality,
            max_concurrent_downloads=concurrency,
            theme_mode=_coerce_enum(
                ThemeMode, data.get("theme_mode"), base.theme_mode
            ),
            color_theme=str(data.get("color_theme") or base.color_theme),
            language=_coerce_enum(Language, data.get("language"), base.language),
            embed_metadata=bool(
                data.get("embed_metadata", base.embed_metadata)
            ),
            embed_thumbnail=bool(
                data.get("embed_thumbnail", base.embed_thumbnail)
            ),
            create_collection_subfolders=bool(
                data.get(
                    "create_collection_subfolders",
                    base.create_collection_subfolders,
                )
            ),
            check_updates=bool(data.get("check_updates", base.check_updates)),
            ffmpeg_path=str(ffmpeg_path) if ffmpeg_path else None,
            spotify_client_id=str(data.get("spotify_client_id") or ""),
            spotify_client_secret=str(data.get("spotify_client_secret") or ""),
        )

    @property
    def spotify_configured(self) -> bool:
        """Whether Spotify credentials are present."""
        return bool(self.spotify_client_id and self.spotify_client_secret)


class SettingsManager:
    """Loads, persists and broadcasts changes to :class:`Settings`.

    Thread-safe: the in-memory snapshot is swapped atomically under a lock and
    listeners are notified outside the lock.
    """

    def __init__(self, paths: AppPaths | None = None) -> None:
        self._paths = paths or get_paths()
        self._config_file: Path = self._paths.config_file
        self._lock = threading.RLock()
        self._listeners: list[SettingsListener] = []
        self._settings: Settings = self._load()

    # -- Public API ---------------------------------------------------------
    @property
    def current(self) -> Settings:
        """The current, immutable settings snapshot."""
        with self._lock:
            return self._settings

    def update(self, **changes: Any) -> Settings:
        """Replace one or more fields, persist and notify listeners.

        Returns:
            The new settings snapshot.
        """
        with self._lock:
            new_settings = replace(self._settings, **changes)
            self._settings = new_settings
            self._save(new_settings)
        self._notify(new_settings)
        return new_settings

    def reset(self) -> Settings:
        """Restore all settings to their defaults."""
        return self.replace(Settings.defaults(self._paths))

    def replace(self, settings: Settings) -> Settings:
        """Replace the entire settings snapshot."""
        with self._lock:
            self._settings = settings
            self._save(settings)
        self._notify(settings)
        return settings

    def add_listener(self, listener: SettingsListener) -> None:
        """Register a callback invoked whenever settings change."""
        with self._lock:
            if listener not in self._listeners:
                self._listeners.append(listener)

    def remove_listener(self, listener: SettingsListener) -> None:
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)

    # -- Internals ----------------------------------------------------------
    def _load(self) -> Settings:
        if not self._config_file.exists():
            settings = Settings.defaults(self._paths)
            self._save(settings)
            return settings
        try:
            raw = self._config_file.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, json.JSONDecodeError):
            # Corrupt or unreadable: fall back to defaults without crashing.
            return Settings.defaults(self._paths)
        return Settings.from_dict(data, self._paths)

    def _save(self, settings: Settings) -> None:
        self._config_file.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(settings.to_dict(), indent=2, ensure_ascii=False)
        # Atomic write: write to a temp file then replace.
        tmp = self._config_file.with_suffix(".tmp")
        try:
            tmp.write_text(payload, encoding="utf-8")
            tmp.replace(self._config_file)
        except OSError:
            # Best-effort persistence; never crash on a failed save.
            if tmp.exists():
                tmp.unlink(missing_ok=True)

    def _notify(self, settings: Settings) -> None:
        with self._lock:
            listeners = list(self._listeners)
        for listener in listeners:
            try:
                listener(settings)
            except Exception:  # noqa: BLE001 - listeners must never break saves
                pass


# --- Helper coercions ------------------------------------------------------
def _coerce_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def _coerce_enum(enum_cls: Any, value: Any, default: Any) -> Any:
    try:
        return enum_cls(str(value).lower())
    except (ValueError, AttributeError):
        return default


# --- Module-level singleton ------------------------------------------------
_manager: SettingsManager | None = None
_manager_lock = threading.Lock()


def get_settings_manager() -> SettingsManager:
    """Return the process-wide :class:`SettingsManager` (lazily created)."""
    global _manager
    if _manager is None:
        with _manager_lock:
            if _manager is None:
                _manager = SettingsManager()
    return _manager
