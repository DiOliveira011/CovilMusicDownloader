"""Locate the FFmpeg/FFprobe binaries the download engine relies on.

Resolution order:
    1. An explicit path configured by the user in Settings.
    2. A binary bundled alongside the application (``<bundle>/bin``).
    3. The system ``PATH``.
    4. Well-known install locations on Windows.
"""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from covil.config.paths import get_paths
from covil.utils.logger import get_logger

_log = get_logger("services.ffmpeg")

_FFMPEG_EXE = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
_FFPROBE_EXE = "ffprobe.exe" if os.name == "nt" else "ffprobe"


@dataclass(frozen=True, slots=True)
class FFmpegInfo:
    """The result of locating FFmpeg.

    Attributes:
        ffmpeg_path: Absolute path to ``ffmpeg``, or ``None`` if unavailable.
        ffprobe_path: Absolute path to ``ffprobe``, or ``None``.
        location_dir: Directory that should be handed to yt-dlp's
            ``ffmpeg_location`` option, or ``None``.
    """

    ffmpeg_path: str | None
    ffprobe_path: str | None

    @property
    def available(self) -> bool:
        """Whether a usable FFmpeg binary was found."""
        return self.ffmpeg_path is not None

    @property
    def location_dir(self) -> str | None:
        """Directory containing the binaries (for ``yt-dlp``)."""
        if self.ffmpeg_path:
            return str(Path(self.ffmpeg_path).parent)
        return None


class FFmpegLocator:
    """Finds FFmpeg, caching the resolved result."""

    def __init__(self, configured_path: str | None = None) -> None:
        self._configured_path = configured_path
        self._cached: FFmpegInfo | None = None

    def locate(self, *, force: bool = False) -> FFmpegInfo:
        """Resolve FFmpeg, returning a cached result unless ``force`` is set."""
        if self._cached is not None and not force:
            return self._cached

        ffmpeg = self._find(_FFMPEG_EXE, self._configured_path)
        # ffprobe usually sits next to ffmpeg.
        ffprobe = None
        if ffmpeg:
            sibling = Path(ffmpeg).parent / _FFPROBE_EXE
            ffprobe = str(sibling) if sibling.exists() else self._find(_FFPROBE_EXE)
        else:
            ffprobe = self._find(_FFPROBE_EXE)

        info = FFmpegInfo(ffmpeg_path=ffmpeg, ffprobe_path=ffprobe)
        self._cached = info
        if info.available:
            _log.info("FFmpeg located at %s", info.ffmpeg_path)
        else:
            _log.warning("FFmpeg not found on this system")
        return info

    # -- Internals ----------------------------------------------------------
    def _find(self, exe_name: str, configured: str | None = None) -> str | None:
        # 1. Explicit configured path (file or containing directory).
        if configured:
            resolved = self._resolve_configured(configured, exe_name)
            if resolved:
                return resolved

        # 2. Bundled binary.
        bundled = get_paths().bundle_root / "bin" / exe_name
        if bundled.exists():
            return str(bundled)

        # 3. System PATH.
        on_path = shutil.which(exe_name)
        if on_path:
            return on_path

        # 4. Common Windows locations.
        for candidate in self._windows_candidates(exe_name):
            if candidate.exists():
                return str(candidate)
        return None

    @staticmethod
    def _resolve_configured(configured: str, exe_name: str) -> str | None:
        path = Path(configured)
        if path.is_file():
            return str(path)
        if path.is_dir():
            candidate = path / exe_name
            if candidate.exists():
                return str(candidate)
        return None

    @staticmethod
    def _windows_candidates(exe_name: str) -> list[Path]:
        if os.name != "nt":
            return []
        roots = [
            os.environ.get("ProgramFiles", r"C:\Program Files"),  # noqa: SIM112
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),  # noqa: SIM112
            os.environ.get("LOCALAPPDATA", ""),
        ]
        candidates: list[Path] = []
        for root in roots:
            if not root:
                continue
            base = Path(root)
            candidates.extend(
                [
                    base / "ffmpeg" / "bin" / exe_name,
                    base / "FFmpeg" / "bin" / exe_name,
                    base / "Microsoft" / "WinGet" / "Links" / exe_name,
                ]
            )
        return candidates
