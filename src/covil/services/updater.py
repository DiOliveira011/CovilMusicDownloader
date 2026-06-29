"""Check GitHub Releases for a newer version of the application.

This is a *notifier*, not a self-replacing updater: it reports whether a newer
release exists and where to download it. Any failure (offline, repo missing,
rate-limited) degrades silently to "no update".
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from covil.config.constants import APP_REPOSITORY, APP_VERSION, USER_AGENT
from covil.utils.logger import get_logger

_log = get_logger("services.updater")

_VERSION_RE = re.compile(r"(\d+)\.(\d+)\.(\d+)")


@dataclass(frozen=True, slots=True)
class UpdateInfo:
    """Details of an available newer release."""

    version: str
    url: str
    notes: str = ""


class UpdateService:
    """Queries the GitHub Releases API for the latest version."""

    def __init__(self, repository: str = APP_REPOSITORY) -> None:
        self._api_url = self._to_api_url(repository)

    def check_latest(self, current_version: str = APP_VERSION) -> UpdateInfo | None:
        """Return :class:`UpdateInfo` if a newer release exists, else ``None``."""
        if not self._api_url:
            return None
        try:
            import requests

            from covil.config.constants import HTTP_TIMEOUT_SECONDS

            response = requests.get(
                self._api_url,
                timeout=HTTP_TIMEOUT_SECONDS,
                headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"},
            )
            if response.status_code != 200:
                return None
            data = response.json()
        except Exception as exc:  # noqa: BLE001 - never disturb the user
            _log.debug("Update check failed: %s", exc)
            return None

        tag = str(data.get("tag_name") or data.get("name") or "")
        latest = _parse_version(tag)
        current = _parse_version(current_version)
        if latest is None or latest <= current:
            return None
        return UpdateInfo(
            version=tag.lstrip("vV"),
            url=str(data.get("html_url") or APP_REPOSITORY),
            notes=str(data.get("body") or "")[:500],
        )

    @staticmethod
    def _to_api_url(repository: str) -> str | None:
        """Convert a GitHub repo URL to its 'latest release' API endpoint."""
        match = re.search(r"github\.com/([^/]+)/([^/]+)", repository)
        if not match:
            return None
        owner, repo = match.group(1), match.group(2).removesuffix(".git")
        return f"https://api.github.com/repos/{owner}/{repo}/releases/latest"


def _parse_version(value: str) -> tuple[int, int, int] | None:
    match = _VERSION_RE.search(value or "")
    if not match:
        return None
    return (int(match.group(1)), int(match.group(2)), int(match.group(3)))
