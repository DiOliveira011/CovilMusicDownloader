"""Run blocking work off the UI thread and marshal results back safely.

Tkinter is single-threaded: widgets may only be touched from the main loop. This
helper runs a callable in a thread pool and delivers the result (or error) back
on the UI thread via ``widget.after`` so views never block and never race.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any, TypeVar

from covil.core.exceptions import CovilError
from covil.utils.logger import get_logger

_log = get_logger("gui.async")

T = TypeVar("T")


class TaskRunner:
    """Schedules background callables and posts their results to the UI thread."""

    def __init__(self, widget: Any, *, max_workers: int = 4) -> None:
        self._widget = widget
        self._executor = ThreadPoolExecutor(
            max_workers=max_workers, thread_name_prefix="covil-ui"
        )
        self._alive = True

    def run(
        self,
        func: Callable[[], T],
        *,
        on_success: Callable[[T], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        """Execute ``func`` in the background.

        ``on_success`` / ``on_error`` are invoked on the UI thread. Errors are
        passed through as :class:`CovilError` where possible.
        """

        def worker() -> None:
            try:
                result = func()
            except CovilError as exc:
                # Bind ``exc`` now: the except-name is cleared after this block,
                # but the callback runs later on the UI thread.
                self._post(lambda error=exc: on_error(error) if on_error else None)
            except Exception as exc:  # noqa: BLE001 - surface unexpected errors
                _log.exception("Background task failed")
                wrapped = CovilError(
                    str(exc), user_message="Something went wrong. Please try again."
                )
                self._post(lambda: on_error(wrapped) if on_error else None)
            else:
                self._post(lambda: on_success(result) if on_success else None)

        self._executor.submit(worker)

    def post(self, callback: Callable[[], None]) -> None:
        """Schedule ``callback`` to run on the UI thread."""
        self._post(callback)

    def _post(self, callback: Callable[[], None]) -> None:
        if not self._alive:
            return
        try:
            self._widget.after(0, callback)
        except Exception:  # noqa: BLE001 - widget may have been destroyed
            pass

    def shutdown(self) -> None:
        """Stop accepting new work and release the pool."""
        self._alive = False
        self._executor.shutdown(wait=False)
