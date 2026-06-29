"""Services layer.

All business logic lives here. The GUI depends on these services and never on
the network, filesystem or database directly. Services are deliberately small
and single-responsibility, favouring composition.
"""

from __future__ import annotations
