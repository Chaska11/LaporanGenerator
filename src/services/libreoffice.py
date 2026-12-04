"""Shared LibreOffice discovery and DOCX -> PDF conversion.

Keeping the candidate list in one place means both report generation and
template thumbnail rendering behave the same on macOS, Windows, and Linux,
including a user-configured ``soffice`` path from Settings.
"""

import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from utils.app_paths import APP_DATA_DIR

log = logging.getLogger(__name__)

# A dedicated profile keeps headless conversions away from the user's own
# LibreOffice session (and its locks), which otherwise makes soffice hang.
LIBREOFFICE_PROFILE_DIR = APP_DATA_DIR / "libreoffice_profile"


def candidates(settings=None) -> list[str]:
    """Return the ``soffice`` executables to try, most specific first."""
    commands = ["soffice"]
    if sys.platform == "darwin":
        commands.append("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    elif os.name == "nt":
        commands += [
            r"C:\Program Files\LibreOffice\program\soffice.exe",
            r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
        ]

    # A user override from Settings always wins (non-default installs,
    # portable LibreOffice, non-standard install drives).
    configured = settings.get_libreoffice_path() if settings is not None else ""
    if configured and configured.strip():
        commands.insert(0, configured.strip())

    return commands


def available(settings=None) -> bool:
    """Cheap check (no process launch) for whether LibreOffice can be found."""
    for command in candidates(settings):
        if Path(command).exists() or shutil.which(command):
            return True
    return False


def convert_to_pdf(docx_path: Path, pdf_path: Path, settings=None, timeout: int = 60) -> bool:
    """Convert ``docx_path`` to ``pdf_path`` using the first working LibreOffice."""
    # Keep an existing Path object as-is: tests monkeypatch os.name to
    # exercise Windows candidates, which would make Path() build a
    # WindowsPath that cannot be instantiated on this host.
    docx_path = docx_path if isinstance(docx_path, Path) else Path(docx_path)
    pdf_path = pdf_path if isinstance(pdf_path, Path) else Path(pdf_path)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    LIBREOFFICE_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    produced_path = pdf_path.parent / f"{docx_path.stem}.pdf"

    for command in candidates(settings):
        # LibreOffice refuses to overwrite sometimes and silently keeps an
        # older PDF, which would make a failed conversion look successful.
        for stale in {pdf_path, produced_path}:
            try:
                stale.unlink()
            except FileNotFoundError:
                pass

        try:
            result = subprocess.run(
                [
                    command,
                    f"-env:UserInstallation={LIBREOFFICE_PROFILE_DIR.as_uri()}",
                    "--headless",
                    "--norestore",
                    "--nologo",
                    "--nodefault",
                    "--nofirststartwizard",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(pdf_path.parent),
                    str(docx_path),
                ],
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except FileNotFoundError:
            continue
        except subprocess.TimeoutExpired:
            log.warning("Konversi PDF via %s melewati batas waktu %s detik.", command, timeout)
            continue

        if result.returncode != 0 or not produced_path.exists():
            continue

        if produced_path != pdf_path:
            produced_path.replace(pdf_path)
        return True

    return False
