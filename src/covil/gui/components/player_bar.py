"""A bottom playback bar driven by :class:`PlayerService`.

Shows the current track, a seek slider with elapsed/total time, play/pause,
stop and a volume control. Position is polled with ``after`` while playing; the
slider yields to the user briefly after a manual seek so the poll loop doesn't
fight the drag.
"""

from __future__ import annotations

import time

import customtkinter as ctk

from covil.gui.theme import Fonts, Palette
from covil.services.player import PlayerService
from covil.utils.formatting import format_duration, truncate

_POLL_MS = 400
_SEEK_GRACE_S = 0.6


class PlayerBar(ctk.CTkFrame):
    """Compact transport controls for the in-app audio player."""

    def __init__(self, master: ctk.CTkBaseClass, player: PlayerService) -> None:
        super().__init__(master, fg_color=Palette.SIDEBAR, corner_radius=0, height=74)
        self.grid_propagate(False)
        self._player = player
        self._poll_id: str | None = None
        self._last_user_seek = 0.0
        self._duration = 0.0

        self.grid_columnconfigure(2, weight=1)

        # Transport buttons.
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=0, column=0, padx=(16, 12), pady=16)
        self._play_btn = ctk.CTkButton(
            controls, text="▶", width=44, height=44, corner_radius=22,
            font=(Fonts.TITLE[0], 16), command=self._toggle,
        )
        self._play_btn.pack(side="left")
        ctk.CTkButton(
            controls, text="⏹", width=40, height=40, corner_radius=20,
            fg_color=Palette.SURFACE_ALT, hover_color=Palette.SURFACE_HOVER,
            text_color=Palette.TEXT, font=(Fonts.BODY[0], 14), command=self._stop,
        ).pack(side="left", padx=(8, 0))

        # Track title.
        self._title = ctk.CTkLabel(
            self, text="Nothing playing", font=Fonts.BODY_BOLD,
            text_color=Palette.TEXT_MUTED, width=200, anchor="w",
        )
        self._title.grid(row=0, column=1, sticky="w", pady=16)

        # Seek slider + times.
        seek = ctk.CTkFrame(self, fg_color="transparent")
        seek.grid(row=0, column=2, sticky="ew", padx=14, pady=16)
        seek.grid_columnconfigure(1, weight=1)
        self._cur_time = ctk.CTkLabel(
            seek, text="0:00", font=Fonts.CAPTION, text_color=Palette.TEXT_FAINT, width=44
        )
        self._cur_time.grid(row=0, column=0)
        self._progress = ctk.CTkSlider(
            seek, from_=0, to=1, number_of_steps=1000, command=self._on_seek
        )
        self._progress.set(0)
        self._progress.grid(row=0, column=1, sticky="ew", padx=8)
        self._tot_time = ctk.CTkLabel(
            seek, text="0:00", font=Fonts.CAPTION, text_color=Palette.TEXT_FAINT, width=44
        )
        self._tot_time.grid(row=0, column=2)

        # Volume.
        volume = ctk.CTkFrame(self, fg_color="transparent")
        volume.grid(row=0, column=3, padx=(8, 18), pady=16)
        ctk.CTkLabel(volume, text="🔊", font=(Fonts.BODY[0], 14)).pack(side="left", padx=(0, 6))
        vol_slider = ctk.CTkSlider(
            volume, from_=0, to=1, number_of_steps=100, width=96, command=self._on_volume
        )
        vol_slider.set(1.0)
        vol_slider.pack(side="left")

    # -- API ----------------------------------------------------------------
    def play(self, path: str, title: str) -> None:
        """Start playing ``path``; raises :class:`PlaybackError` on failure."""
        self._player.play(path)  # may raise PlaybackError
        self._title.configure(text=truncate(title, 40), text_color=Palette.TEXT)
        self._play_btn.configure(text="⏸")
        self._start_poll()

    def shutdown(self) -> None:
        self._cancel_poll()
        self._player.shutdown()

    # -- Controls -----------------------------------------------------------
    def _toggle(self) -> None:
        if not self._player.is_active:
            return
        playing = self._player.toggle()
        self._play_btn.configure(text="⏸" if playing else "▶")

    def _stop(self) -> None:
        self._player.stop()
        self._cancel_poll()
        self._play_btn.configure(text="▶")
        self._progress.set(0)
        self._cur_time.configure(text="0:00")
        self._title.configure(text="Nothing playing", text_color=Palette.TEXT_MUTED)

    def _on_seek(self, value: float) -> None:
        self._last_user_seek = time.monotonic()
        if self._duration > 0:
            seconds = value * self._duration
            self._player.seek(seconds)
            self._cur_time.configure(text=format_duration(seconds))

    def _on_volume(self, value: float) -> None:
        self._player.set_volume(value)

    # -- Polling ------------------------------------------------------------
    def _start_poll(self) -> None:
        self._cancel_poll()
        self._poll()

    def _cancel_poll(self) -> None:
        if self._poll_id is not None:
            try:
                self.after_cancel(self._poll_id)
            except Exception:  # noqa: BLE001
                pass
            self._poll_id = None

    def _poll(self) -> None:
        if not self._player.is_active:
            self._play_btn.configure(text="▶")
            self._progress.set(0)
            self._poll_id = None
            return
        duration = self._player.duration()
        position = self._player.position()
        self._duration = duration
        if duration > 0 and time.monotonic() - self._last_user_seek > _SEEK_GRACE_S:
            self._progress.set(min(position / duration, 1.0))
            self._cur_time.configure(text=format_duration(position))
        self._tot_time.configure(text=format_duration(duration))
        self._play_btn.configure(text="⏸" if self._player.is_playing else "▶")
        self._poll_id = self.after(_POLL_MS, self._poll)
