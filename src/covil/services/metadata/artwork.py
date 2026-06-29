"""Cover-art retrieval and normalisation.

Downloads a thumbnail URL and converts it to a square JPEG suitable for
embedding into audio tags. All failures degrade gracefully to ``None`` — cover
art is a nice-to-have, never a reason to fail a download.
"""

from __future__ import annotations

import io

import requests

from covil.config.constants import HTTP_TIMEOUT_SECONDS, USER_AGENT
from covil.utils.logger import get_logger

_log = get_logger("services.metadata.artwork")

#: MIME type of the artwork produced by :func:`fetch_artwork`.
ARTWORK_MIME = "image/jpeg"

_MAX_EDGE = 600


def fetch_artwork(url: str | None, *, square: bool = True) -> bytes | None:
    """Download ``url`` and return normalised JPEG bytes, or ``None``.

    Args:
        url: Remote image URL (typically a YouTube/Spotify thumbnail).
        square: When ``True`` the image is centre-cropped to a square.
    """
    if not url:
        return None
    try:
        response = requests.get(
            url,
            timeout=HTTP_TIMEOUT_SECONDS,
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
        raw = response.content
    except requests.RequestException as exc:
        _log.debug("Artwork download failed for %s: %s", url, exc)
        return None

    return _normalise(raw, square=square)


def _normalise(raw: bytes, *, square: bool) -> bytes | None:
    """Convert raw image bytes to an embeddable JPEG using Pillow if available."""
    try:
        from PIL import Image
    except ImportError:  # pragma: no cover - Pillow is a hard dependency
        return raw

    try:
        with Image.open(io.BytesIO(raw)) as image:
            image = image.convert("RGB")
            if square:
                image = _center_square(image)
            image.thumbnail((_MAX_EDGE, _MAX_EDGE))
            buffer = io.BytesIO()
            image.save(buffer, format="JPEG", quality=90)
            return buffer.getvalue()
    except Exception as exc:  # noqa: BLE001 - never break a download over art
        _log.debug("Artwork normalisation failed: %s", exc)
        return raw


def _center_square(image: object) -> object:
    """Centre-crop a Pillow image to a square."""
    width, height = image.size  # type: ignore[attr-defined]
    if width == height:
        return image
    edge = min(width, height)
    left = (width - edge) // 2
    top = (height - edge) // 2
    return image.crop((left, top, left + edge, top + edge))  # type: ignore[attr-defined]
