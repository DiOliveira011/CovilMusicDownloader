"""Asynchronous thumbnail loading with in-memory and on-disk caching.

Network and image decoding happen on a worker thread; the resulting
``CTkImage`` is created and delivered on the UI thread. Failures are silent —
artwork is decorative and must never break the UI.
"""

from __future__ import annotations

import hashlib
import io
from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk

from covil.config.constants import HTTP_TIMEOUT_SECONDS, USER_AGENT
from covil.gui.async_runner import TaskRunner
from covil.utils.logger import get_logger

_log = get_logger("gui.images")

ImageReady = Callable[[ctk.CTkImage], None]


class ImageLoader:
    """Loads remote images into ``CTkImage`` objects without blocking the UI."""

    def __init__(self, runner: TaskRunner, cache_dir: Path) -> None:
        self._runner = runner
        self._cache_dir = cache_dir
        self._memory: dict[str, ctk.CTkImage] = {}
        try:
            self._cache_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass

    def load(
        self,
        url: str | None,
        size: tuple[int, int],
        on_ready: ImageReady,
    ) -> None:
        """Asynchronously load ``url`` at ``size`` and call ``on_ready``.

        No-ops for blank URLs. Cached images are delivered immediately.
        """
        if not url:
            return
        key = f"{url}@{size[0]}x{size[1]}"
        cached = self._memory.get(key)
        if cached is not None:
            on_ready(cached)
            return

        def work() -> object | None:
            return self._load_pil(url, size)

        def done(image: object | None) -> None:
            if image is None:
                return
            ctk_image = ctk.CTkImage(light_image=image, dark_image=image, size=size)
            self._memory[key] = ctk_image
            on_ready(ctk_image)

        self._runner.run(work, on_success=done, on_error=lambda _exc: None)

    # -- Internals ----------------------------------------------------------
    def _load_pil(self, url: str, size: tuple[int, int]) -> object | None:
        from PIL import Image

        raw = self._read_cache(url)
        if raw is None:
            raw = self._download(url)
            if raw is None:
                return None
            self._write_cache(url, raw)
        try:
            with Image.open(io.BytesIO(raw)) as image:
                return self._fit(image.convert("RGB"), size)
        except Exception as exc:  # noqa: BLE001
            _log.debug("Image decode failed for %s: %s", url, exc)
            return None

    @staticmethod
    def _fit(image: object, size: tuple[int, int]) -> object:
        """Cover-crop ``image`` to exactly ``size`` (centre)."""
        from PIL import Image

        target_w, target_h = size
        src_w, src_h = image.size  # type: ignore[attr-defined]
        scale = max(target_w / src_w, target_h / src_h)
        new_size = (max(1, int(src_w * scale)), max(1, int(src_h * scale)))
        resized = image.resize(new_size, Image.LANCZOS)  # type: ignore[attr-defined]
        left = (resized.size[0] - target_w) // 2
        top = (resized.size[1] - target_h) // 2
        return resized.crop((left, top, left + target_w, top + target_h))

    def _download(self, url: str) -> bytes | None:
        import requests

        try:
            response = requests.get(
                url,
                timeout=HTTP_TIMEOUT_SECONDS,
                headers={"User-Agent": USER_AGENT},
            )
            response.raise_for_status()
            return response.content
        except Exception as exc:  # noqa: BLE001
            _log.debug("Image download failed for %s: %s", url, exc)
            return None

    def _cache_path(self, url: str) -> Path:
        digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
        return self._cache_dir / f"{digest}.img"

    def _read_cache(self, url: str) -> bytes | None:
        path = self._cache_path(url)
        try:
            if path.exists():
                return path.read_bytes()
        except OSError:
            pass
        return None

    def _write_cache(self, url: str, raw: bytes) -> None:
        try:
            self._cache_path(url).write_bytes(raw)
        except OSError:
            pass
