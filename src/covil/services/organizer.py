"""Decide where a downloaded track should live on disk.

Encapsulates the folder/filename conventions so the downloader stays focused on
downloading. Single tracks get their own folder; collections get a shared
folder with zero-padded track numbers.
"""

from __future__ import annotations

from pathlib import Path

from covil.core.models import DownloadTask
from covil.utils.formatting import sanitize_filename


def plan_output_path(task: DownloadTask) -> Path:
    """Return the absolute output path (with extension) for ``task``.

    Conventions:
        * Collection (playlist/album): ``<dest>/<Collection>/NN - Title.ext``
        * Single track: ``<dest>/<Title>/Title.ext``
    """
    base = Path(task.destination_dir)
    extension = task.audio_format.extension
    title = sanitize_filename(task.track.title)

    if task.collection_name:
        folder = base / sanitize_filename(task.collection_name)
        number = task.track.track_number or task.index
        filename = f"{number:02d} - {title}"
    else:
        folder = base / title
        filename = title

    return folder / f"{filename}.{extension}"


def ensure_unique(path: Path) -> Path:
    """Return ``path`` or a numbered variant that does not yet exist.

    e.g. ``Song.mp3`` -> ``Song (1).mp3`` if the original is present.
    """
    if not path.exists():
        return path
    stem, suffix, parent = path.stem, path.suffix, path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1
