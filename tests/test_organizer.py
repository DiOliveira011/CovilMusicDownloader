"""Tests for output path planning."""

from __future__ import annotations

from pathlib import Path

from covil.core.enums import AudioFormat
from covil.core.models import DownloadTask, TrackInfo
from covil.services.organizer import ensure_unique, plan_output_path


def _task(**kwargs) -> DownloadTask:
    track = TrackInfo(title=kwargs.pop("title", "Song"), artists=["Artist"])
    track.track_number = kwargs.pop("track_number", None)
    defaults = {
        "track": track,
        "audio_format": AudioFormat.MP3,
        "quality_kbps": 320,
        "destination_dir": str(kwargs.pop("dest", "/tmp/dl")),
    }
    defaults.update(kwargs)
    return DownloadTask(**defaults)


def test_single_track_gets_its_own_folder(tmp_path: Path) -> None:
    task = _task(title="My Song", dest=tmp_path)
    out = plan_output_path(task)
    assert out == tmp_path / "My Song" / "My Song.mp3"


def test_collection_uses_padded_track_number(tmp_path: Path) -> None:
    task = _task(
        title="Track A",
        dest=tmp_path,
        collection_name="Best Of",
        track_number=3,
    )
    out = plan_output_path(task)
    assert out == tmp_path / "Best Of" / "03 - Track A.mp3"


def test_collection_falls_back_to_index(tmp_path: Path) -> None:
    task = _task(title="Track A", dest=tmp_path, collection_name="Mix", index=7)
    out = plan_output_path(task)
    assert out.name == "07 - Track A.mp3"


def test_format_changes_extension(tmp_path: Path) -> None:
    task = _task(title="Song", dest=tmp_path, audio_format=AudioFormat.FLAC)
    assert plan_output_path(task).suffix == ".flac"


def test_ensure_unique(tmp_path: Path) -> None:
    target = tmp_path / "Song.mp3"
    assert ensure_unique(target) == target
    target.write_text("x")
    assert ensure_unique(target) == tmp_path / "Song (1).mp3"
