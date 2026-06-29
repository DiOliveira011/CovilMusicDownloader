"""Write metadata and cover art into downloaded audio files via Mutagen.

Supports MP3 (ID3v2), FLAC (Vorbis comments) and WAV (ID3 chunk). Designed to
never raise on common edge cases — tagging failures are logged and surfaced as
:class:`MetadataError` only when explicitly requested.
"""

from __future__ import annotations

from pathlib import Path

from covil.core.enums import AudioFormat
from covil.core.exceptions import MetadataError
from covil.core.models import TrackInfo
from covil.services.metadata.artwork import ARTWORK_MIME
from covil.utils.logger import get_logger

_log = get_logger("services.metadata.tagger")


class MetadataTagger:
    """Embeds :class:`TrackInfo` metadata into an audio file."""

    def tag(
        self,
        file_path: str | Path,
        track: TrackInfo,
        audio_format: AudioFormat,
        *,
        cover_bytes: bytes | None = None,
    ) -> None:
        """Write tags for ``track`` into ``file_path``.

        Args:
            file_path: Path to the audio file to tag.
            track: Source metadata.
            audio_format: Determines which tag container to use.
            cover_bytes: Optional JPEG cover art (see
                :func:`covil.services.metadata.artwork.fetch_artwork`).

        Raises:
            MetadataError: If tags could not be written.
        """
        path = Path(file_path)
        if not path.exists():
            raise MetadataError(f"Cannot tag missing file: {path}")

        try:
            if audio_format is AudioFormat.FLAC:
                self._tag_flac(path, track, cover_bytes)
            elif audio_format is AudioFormat.MP4:
                self._tag_mp4(path, track, cover_bytes)
            else:
                # MP3 and WAV both use ID3 frames.
                self._tag_id3(path, track, cover_bytes, audio_format)
        except MetadataError:
            raise
        except Exception as exc:  # noqa: BLE001 - normalise all tag failures
            _log.warning("Failed to tag %s: %s", path.name, exc)
            raise MetadataError(str(exc)) from exc

    # -- ID3 (MP3 / WAV) ----------------------------------------------------
    def _tag_id3(
        self,
        path: Path,
        track: TrackInfo,
        cover_bytes: bytes | None,
        audio_format: AudioFormat,
    ) -> None:
        from mutagen.id3 import (
            APIC,
            ID3,
            TALB,
            TDRC,
            TIT2,
            TPE1,
            TRCK,
            ID3NoHeaderError,
        )

        try:
            tags = ID3(path)
        except ID3NoHeaderError:
            tags = ID3()

        tags.setall("TIT2", [TIT2(encoding=3, text=track.title)])
        tags.setall("TPE1", [TPE1(encoding=3, text=track.joined_artists)])
        if track.album:
            tags.setall("TALB", [TALB(encoding=3, text=track.album)])
        if track.year:
            tags.setall("TDRC", [TDRC(encoding=3, text=str(track.year))])
        if track.track_number:
            trck = (
                f"{track.track_number}/{track.total_tracks}"
                if track.total_tracks
                else str(track.track_number)
            )
            tags.setall("TRCK", [TRCK(encoding=3, text=trck)])
        if cover_bytes:
            tags.delall("APIC")
            tags.add(
                APIC(
                    encoding=3,
                    mime=ARTWORK_MIME,
                    type=3,  # front cover
                    desc="Cover",
                    data=cover_bytes,
                )
            )
        tags.save(path, v2_version=3)

    # -- FLAC ---------------------------------------------------------------
    def _tag_flac(
        self,
        path: Path,
        track: TrackInfo,
        cover_bytes: bytes | None,
    ) -> None:
        from mutagen.flac import FLAC, Picture

        audio = FLAC(path)
        audio["title"] = track.title
        audio["artist"] = track.joined_artists
        if track.album:
            audio["album"] = track.album
        if track.year:
            audio["date"] = str(track.year)
        if track.track_number:
            audio["tracknumber"] = str(track.track_number)
            if track.total_tracks:
                audio["tracktotal"] = str(track.total_tracks)

        if cover_bytes:
            audio.clear_pictures()
            picture = Picture()
            picture.type = 3  # front cover
            picture.mime = ARTWORK_MIME
            picture.desc = "Cover"
            picture.data = cover_bytes
            audio.add_picture(picture)
        audio.save()

    # -- MP4 (video) --------------------------------------------------------
    def _tag_mp4(
        self,
        path: Path,
        track: TrackInfo,
        cover_bytes: bytes | None,
    ) -> None:
        from mutagen.mp4 import MP4, MP4Cover

        video = MP4(path)
        video["\xa9nam"] = track.title
        video["\xa9ART"] = track.joined_artists
        if track.album:
            video["\xa9alb"] = track.album
        if track.year:
            video["\xa9day"] = str(track.year)
        if track.track_number:
            total = track.total_tracks or 0
            video["trkn"] = [(track.track_number, total)]
        if cover_bytes:
            video["covr"] = [MP4Cover(cover_bytes, imageformat=MP4Cover.FORMAT_JPEG)]
        video.save()
