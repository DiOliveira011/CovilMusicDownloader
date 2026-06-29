"""Tests for the update version comparison logic."""

from __future__ import annotations

import pytest

from covil.services.updater import UpdateService, _parse_version


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("v1.2.3", (1, 2, 3)),
        ("1.0.0", (1, 0, 0)),
        ("release-2.5.9", (2, 5, 9)),
        ("not-a-version", None),
        ("", None),
    ],
)
def test_parse_version(text: str, expected: tuple[int, int, int] | None) -> None:
    assert _parse_version(text) == expected


def test_api_url_construction() -> None:
    service = UpdateService("https://github.com/owner/repo")
    assert service._api_url == "https://api.github.com/repos/owner/repo/releases/latest"


def test_api_url_strips_git_suffix() -> None:
    service = UpdateService("https://github.com/owner/repo.git")
    assert service._api_url.endswith("/repos/owner/repo/releases/latest")


def test_invalid_repo_yields_no_check() -> None:
    service = UpdateService("not a url")
    assert service._api_url is None
    assert service.check_latest("1.0.0") is None
