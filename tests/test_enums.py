"""Tests for the AudioFormat enum, including the MP4 video format."""

from __future__ import annotations

from covil.core.enums import AudioFormat


def test_audio_formats_are_audio() -> None:
    for fmt in (AudioFormat.MP3, AudioFormat.FLAC, AudioFormat.WAV):
        assert fmt.is_audio
        assert not fmt.is_video


def test_mp4_is_video() -> None:
    assert AudioFormat.MP4.is_video
    assert not AudioFormat.MP4.is_audio
    assert AudioFormat.MP4.extension == "mp4"
    assert not AudioFormat.MP4.is_lossless
    assert not AudioFormat.MP4.supports_quality


def test_only_mp3_supports_quality() -> None:
    assert AudioFormat.MP3.supports_quality
    assert not AudioFormat.FLAC.supports_quality
    assert not AudioFormat.WAV.supports_quality


def test_from_value_parses_mp4() -> None:
    assert AudioFormat.from_value("MP4", AudioFormat.MP3) is AudioFormat.MP4
    assert AudioFormat.from_value("mp4", AudioFormat.MP3) is AudioFormat.MP4
    assert AudioFormat.from_value("ogg", AudioFormat.MP3) is AudioFormat.MP3


def test_every_format_has_display_name() -> None:
    for fmt in AudioFormat:
        assert fmt.display_name
