"""Resolve bundled assets in both development and frozen (PyInstaller) runs."""

import sys
from pathlib import Path


def resource_path(relative_path: str | Path) -> Path:
    """Return the absolute path to an asset (template, icon, ...).

    Paths are relative to the repository root. In a PyInstaller bundle the
    data files are extracted next to the executable under ``sys._MEIPASS``,
    so that location is used instead.
    """
    if getattr(sys, "frozen", False):
        base = Path(sys._MEIPASS)
    else:
        base = Path(__file__).resolve().parent.parent.parent
    return base / relative_path
