"""A small audio playback service wrapping ``just_playback``.

Provides play / pause / resume / stop / seek / volume and position reporting for
MP3, FLAC and WAV. If the backend cannot be loaded (missing dependency or audio
device), :attr:`available` is ``False`` and callers fall back to opening the file
in the system's default player.
"""

from __future__ import annotations

from covil.core.exceptions import PlaybackError
from covil.utils.logger import get_logger

_log = get_logger("services.player")


class PlayerService:
    """Thin, defensive wrapper around an audio playback backend."""

    def __init__(self) -> None:
        self._backend = None
        self._available = False
        self._current_path: str | None = None
        self._volume = 1.0
        try:
            from just_playback import Playback

            self._backend = Playback()
            self._available = True
        except Exception as exc:  # noqa: BLE001 - optional dependency / no audio
            _log.warning("Audio backend unavailable: %s", exc)

    # -- State --------------------------------------------------------------
    @property
    def available(self) -> bool:
        """Whether in-app playback is supported in this environment."""
        return self._available

    @property
    def current_path(self) -> str | None:
        return self._current_path

    @property
    def is_active(self) -> bool:
        return bool(self._available and self._backend and self._backend.active)

    @property
    def is_playing(self) -> bool:
        return bool(self.is_active and self._backend.playing)

    @property
    def is_paused(self) -> bool:
        return bool(self.is_active and self._backend.paused)

    # -- Controls -----------------------------------------------------------
    def play(self, path: str) -> None:
        """Load ``path`` and start playback from the beginning.

        Raises:
            PlaybackError: If playback is unavailable or fails to start.
        """
        if not self._available or self._backend is None:
            raise PlaybackError(
                "Audio playback is unavailable.",
                user_message="In-app playback isn't available; opening externally.",
            )
        try:
            self._backend.stop()
            self._backend.load_file(path)
            self._backend.set_volume(self._volume)
            self._backend.play()
            self._current_path = path
        except Exception as exc:  # noqa: BLE001
            _log.warning("Playback failed for %s: %s", path, exc)
            raise PlaybackError(
                str(exc),
                user_message="Couldn't play this file; opening externally.",
            ) from exc

    def toggle(self) -> bool:
        """Pause if playing, resume if paused. Returns whether now playing."""
        if not self.is_active:
            return False
        if self._backend.paused:
            self._backend.resume()
            return True
        if self._backend.playing:
            self._backend.pause()
            return False
        return False

    def pause(self) -> None:
        if self.is_playing:
            self._backend.pause()

    def resume(self) -> None:
        if self.is_paused:
            self._backend.resume()

    def stop(self) -> None:
        if self._backend is not None:
            try:
                self._backend.stop()
            except Exception:  # noqa: BLE001
                pass
        self._current_path = None

    def seek(self, seconds: float) -> None:
        if not self.is_active:
            return
        target = max(0.0, min(seconds, self.duration()))
        try:
            self._backend.seek(target)
        except Exception:  # noqa: BLE001
            pass

    def set_volume(self, volume: float) -> None:
        self._volume = max(0.0, min(1.0, volume))
        if self._backend is not None:
            try:
                self._backend.set_volume(self._volume)
            except Exception:  # noqa: BLE001
                pass

    # -- Reporting ----------------------------------------------------------
    def position(self) -> float:
        return float(self._backend.curr_pos) if self.is_active else 0.0

    def duration(self) -> float:
        return float(self._backend.duration) if self.is_active else 0.0

    def shutdown(self) -> None:
        self.stop()
