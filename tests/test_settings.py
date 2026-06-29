"""Tests for settings persistence and validation."""

from __future__ import annotations

import json

from covil.config.paths import AppPaths
from covil.config.settings import Settings, SettingsManager
from covil.core.enums import AudioFormat, ThemeMode


def test_defaults_use_paths(app_paths: AppPaths) -> None:
    settings = Settings.defaults(app_paths)
    assert settings.download_directory == str(app_paths.default_downloads_dir)
    assert settings.audio_format is AudioFormat.MP3


def test_round_trip_serialisation(app_paths: AppPaths) -> None:
    original = Settings.defaults(app_paths)
    restored = Settings.from_dict(original.to_dict(), app_paths)
    assert restored == original


def test_from_dict_ignores_invalid_values(app_paths: AppPaths) -> None:
    data = {
        "audio_format": "ogg",  # unsupported -> falls back to default
        "max_concurrent_downloads": 999,  # clamped
        "theme_mode": "rainbow",  # invalid -> default
    }
    settings = Settings.from_dict(data, app_paths)
    assert settings.audio_format is AudioFormat.MP3
    assert 1 <= settings.max_concurrent_downloads <= 8
    assert settings.theme_mode is ThemeMode.DARK


def test_manager_persists_and_reloads(app_paths: AppPaths) -> None:
    manager = SettingsManager(app_paths)
    manager.update(audio_format=AudioFormat.FLAC, audio_quality_kbps=256)

    # A fresh manager should read what the first one wrote.
    reloaded = SettingsManager(app_paths)
    assert reloaded.current.audio_format is AudioFormat.FLAC
    assert reloaded.current.audio_quality_kbps == 256

    on_disk = json.loads(app_paths.config_file.read_text(encoding="utf-8"))
    assert on_disk["audio_format"] == "flac"


def test_manager_notifies_listeners(app_paths: AppPaths) -> None:
    manager = SettingsManager(app_paths)
    received: list[Settings] = []
    manager.add_listener(received.append)
    manager.update(embed_thumbnail=False)
    assert received and received[-1].embed_thumbnail is False
