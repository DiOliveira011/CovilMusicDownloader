"""Runtime environment fixes applied before the UI toolkit is imported.

On Windows, virtual environments sometimes fail to expose the Tcl/Tk runtime
that ships with the base Python install (``_tkinter`` can't find ``init.tcl``).
We detect the base install's ``tcl`` directory and point the environment at it
so the app launches cleanly from a venv without manual configuration.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def ensure_tk_runtime() -> None:
    """Set ``TCL_LIBRARY`` / ``TK_LIBRARY`` if Tk can't otherwise find them."""
    if os.name != "nt":
        return
    if os.environ.get("TCL_LIBRARY") and os.environ.get("TK_LIBRARY"):
        return

    for root in _candidate_roots():
        tcl_root = root / "tcl"
        if not tcl_root.is_dir():
            continue
        for child in tcl_root.iterdir():
            name = child.name.lower()
            if name.startswith("tcl8") and not os.environ.get("TCL_LIBRARY"):
                os.environ["TCL_LIBRARY"] = str(child)
            elif name.startswith("tk8") and not os.environ.get("TK_LIBRARY"):
                os.environ["TK_LIBRARY"] = str(child)
        if os.environ.get("TCL_LIBRARY") and os.environ.get("TK_LIBRARY"):
            return


def _candidate_roots() -> list[Path]:
    """Locations that may contain a ``tcl`` directory, base install first."""
    roots: list[Path] = []
    for prefix in (sys.base_prefix, sys.prefix, str(Path(sys.executable).parent)):
        if prefix:
            path = Path(prefix)
            if path not in roots:
                roots.append(path)
    return roots
