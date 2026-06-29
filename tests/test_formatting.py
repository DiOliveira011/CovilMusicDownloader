"""Tests for the pure formatting helpers."""

from __future__ import annotations

import pytest

from covil.utils.formatting import (
    format_bytes,
    format_count,
    format_duration,
    format_percent,
    sanitize_filename,
    truncate,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "0 B"),
        (512, "512 B"),
        (1024, "1.0 KB"),
        (1024 * 1024, "1.0 MB"),
        (int(1.5 * 1024 * 1024 * 1024), "1.5 GB"),
        (None, "0 B"),
    ],
)
def test_format_bytes(value: int | None, expected: str) -> None:
    assert format_bytes(value) == expected


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(0, "0:00"), (5, "0:05"), (65, "1:05"), (3661, "1:01:01"), (None, "--:--")],
)
def test_format_duration(seconds: float | None, expected: str) -> None:
    assert format_duration(seconds) == expected


def test_format_percent_clamps() -> None:
    assert format_percent(0.5) == "50%"
    assert format_percent(2.0) == "100%"
    assert format_percent(-1.0) == "0%"


def test_format_count_pluralises() -> None:
    assert format_count(1, "track") == "1 track"
    assert format_count(3, "track") == "3 tracks"
    assert format_count(2, "child", "children") == "2 children"


def test_truncate() -> None:
    assert truncate("hello", 10) == "hello"
    assert truncate("hello world", 8).endswith("…")
    assert len(truncate("hello world", 8)) <= 8


@pytest.mark.parametrize(
    ("name", "expected_clean"),
    [
        ("AC/DC: Back?", "ACDC Back"),
        ("  spaced  ", "spaced"),
        ("trailing...", "trailing"),
        ("", "untitled"),
        ("CON", "_CON"),
    ],
)
def test_sanitize_filename(name: str, expected_clean: str) -> None:
    assert sanitize_filename(name) == expected_clean


def test_sanitize_filename_respects_max_length() -> None:
    result = sanitize_filename("a" * 500, max_length=50)
    assert len(result) <= 50
