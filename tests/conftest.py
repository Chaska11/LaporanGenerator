import os
import sys
from pathlib import Path

import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC_DIR))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


@pytest.fixture()
def db(tmp_path):
    from database.db import init_db

    init_db(tmp_path / "laporan_test.db")
    return tmp_path


@pytest.fixture(autouse=True)
def template_store(tmp_path, monkeypatch):
    """Redirect imported-template storage to a temp dir so tests neither read
    nor pollute ~/.laporan_generator/templates."""
    from services import template_registry

    store = tmp_path / "templates"
    monkeypatch.setattr(template_registry, "TEMPLATE_DIR", store)
    return store
