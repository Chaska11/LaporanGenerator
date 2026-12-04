"""Render the committed thumbnail PNGs for the built-in templates.

Run from the repository root after changing a built-in .docx or the
thumbnail layout:

    .venv/bin/python tools/generate_template_thumbnails.py
"""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtGui import QGuiApplication  # noqa: E402

from services.template_registry import BUILTIN_TEMPLATES  # noqa: E402
from services.template_thumbnail import (  # noqa: E402
    BUILTIN_THUMBNAIL_DIR,
    generate_thumbnail,
)


def main() -> int:
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    output_dir = ROOT / BUILTIN_THUMBNAIL_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    for template in BUILTIN_TEMPLATES:
        output_path = output_dir / f"{template.id}.png"
        print(f"Rendering {template.name} -> {output_path.relative_to(ROOT)}")
        generate_thumbnail(template, output_path=output_path)
        print(f"  OK ({output_path.stat().st_size // 1024} KB)")

    del app
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
