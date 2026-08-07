from pathlib import Path

from docx import Document
from PySide6.QtWidgets import QDialogButtonBox

from services.app_settings_repository import AppSettingsRepository
from services.template_registry import TemplateRegistry
from ui.template_import_dialog import TemplateImportDialog


def _synthetic_template(path: Path) -> None:
    document = Document()
    activity = document.add_table(rows=5, cols=3)
    activity.cell(0, 0).text = "TGL"
    activity.cell(0, 1).text = "RESEP INDIVIDUAL"
    activity.cell(0, 2).text = "UDD"
    activity.cell(1, 0).text = "TGL"
    activity.cell(1, 1).text = "RESEP INDIVIDUAL"
    activity.cell(1, 2).text = "UDD"
    activity.cell(2, 0).text = "1"
    activity.cell(3, 0).text = "2"
    activity.cell(4, 0).text = "TOTAL"
    document.save(str(path))


def test_dialog_constructs(qapp, db):
    dialog = TemplateImportDialog(TemplateRegistry(AppSettingsRepository()))
    assert dialog.browse_button is not None
    assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
    dialog.close()


def test_browse_populates_columns_and_enables_ok(qapp, db, tmp_path, monkeypatch):
    template_path = tmp_path / "laporan.docx"
    _synthetic_template(template_path)

    monkeypatch.setattr(
        "ui.template_import_dialog.QFileDialog.getOpenFileName",
        lambda *args, **kwargs: (str(template_path), ""),
    )

    dialog = TemplateImportDialog(TemplateRegistry(AppSettingsRepository()))
    dialog._browse()

    assert dialog._docx_path == template_path
    assert dialog.columns_table.rowCount() == 2  # two category columns detected
    assert dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
    assert dialog.name_edit.text() == "laporan"
    dialog.close()


def test_browse_cancel_keeps_ok_disabled(qapp, db, monkeypatch):
    monkeypatch.setattr(
        "ui.template_import_dialog.QFileDialog.getOpenFileName",
        lambda *args, **kwargs: ("", ""),
    )

    dialog = TemplateImportDialog(TemplateRegistry(AppSettingsRepository()))
    dialog._browse()

    assert dialog._docx_path is None
    assert not dialog.buttons.button(QDialogButtonBox.Ok).isEnabled()
    dialog.close()


def test_accept_registers_active_template_with_categories(qapp, db, tmp_path, monkeypatch):
    template_path = tmp_path / "laporan.docx"
    _synthetic_template(template_path)

    monkeypatch.setattr(
        "ui.template_import_dialog.QFileDialog.getOpenFileName",
        lambda *args, **kwargs: (str(template_path), ""),
    )

    registry = TemplateRegistry(AppSettingsRepository())
    dialog = TemplateImportDialog(registry)
    dialog._browse()

    assert dialog.columns_table.rowCount() == 2
    # Each detected column is pre-mapped to its detected category, so OK is valid.
    dialog.buttons.button(QDialogButtonBox.Ok).click()
    dialog.close()

    imported = [d for d in registry.all() if d.id.startswith("imported_")]
    assert len(imported) == 1
    assert registry.get_active().id == imported[0].id
    # Imported card content: labels from the chosen categories.
    assert imported[0].categories[0].label in ("Resep Individual", "UDD")
    assert imported[0].categories[1].label in ("Resep Individual", "UDD")
