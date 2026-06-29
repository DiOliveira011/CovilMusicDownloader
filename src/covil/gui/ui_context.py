"""Shared UI context passed to every view.

Bundles the things a view needs (the controller, an async runner, an image
loader and host callbacks) so views stay decoupled from the main window and are
straightforward to construct in isolation.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from covil.controller import AppController
from covil.gui.async_runner import TaskRunner
from covil.gui.components.image_loader import ImageLoader

#: Severity levels accepted by the toast/notification callback.
NotifyLevel = str  # one of: "info", "success", "warning", "error"


@dataclass(slots=True)
class UIContext:
    """Everything a view needs from its host."""

    controller: AppController
    runner: TaskRunner
    images: ImageLoader
    notify: Callable[[str, NotifyLevel], None]
    navigate: Callable[[str], None]
    play: Callable[[str, str], None]  # (file_path, title)
