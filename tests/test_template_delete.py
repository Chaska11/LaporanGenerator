from pathlib import Path

from docx import Document
from PySide6.QtWidgets import QMessageBox

from services.template_registry import (
    BUILTIN_TEMPLATE,
    build_imported_definition,
    detect_template,
)
from ui.main_window import MainWindow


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


def _register_imported_template(window: MainWindow, path: Path):
    detection = detect_template(path)
    selected = [(column.column_index, column.key) for column in detection.columns]
    definition = build_imported_definition(path, "Template Uji", detection, selected)
    window.template_registry.save_imported(definition)
    window.template_registry.set_active(definition.id)
    window.report_state.template = definition
    return definition


def test_delete_button_state_follows_selected_template(qapp, db, tmp_path):
    window = MainWindow()
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(window, path)

    window.dashboard_page.refresh_summary()
    window.input_page.sync_template_selection()

    assert window.dashboard_page.delete_template_button.isEnabled()
    assert window.input_page.delete_template_button.isEnabled()

    window.dashboard_page.template_combo.setCurrentIndex(
        window.dashboard_page.template_combo.findData(BUILTIN_TEMPLATE.id)
    )
    window.input_page.template_combo.setCurrentIndex(
        window.input_page.template_combo.findData(BUILTIN_TEMPLATE.id)
    )

    assert not window.dashboard_page.delete_template_button.isEnabled()
    assert not window.input_page.delete_template_button.isEnabled()

    window.dashboard_page.template_combo.setCurrentIndex(
        window.dashboard_page.template_combo.findData(definition.id)
    )
    window.input_page.template_combo.setCurrentIndex(
        window.input_page.template_combo.findData(definition.id)
    )

    assert window.dashboard_page.delete_template_button.isEnabled()
    assert window.input_page.delete_template_button.isEnabled()


def test_dashboard_delete_button_emits_signal(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(window, path)
    window.dashboard_page.refresh_summary()

    monkeypatch.setattr(
        "ui.main_window.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.No,
    )

    emitted = []
    window.dashboard_page.delete_template_requested.connect(emitted.append)
    window.dashboard_page.delete_template_button.click()

    assert emitted == [definition.id]


def test_input_delete_button_emits_signal(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(window, path)
    window.input_page.sync_template_selection()

    monkeypatch.setattr(
        "ui.main_window.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.No,
    )

    emitted = []
    window.input_page.delete_template_requested.connect(emitted.append)
    window.input_page.delete_template_button.click()

    assert emitted == [definition.id]


def test_delete_template_removes_entry_and_source_file(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(window, path)

    monkeypatch.setattr(
        "ui.main_window.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.Yes,
    )

    window._delete_template(definition.id)

    assert not path.exists()
    assert window.template_registry.get(definition.id) is None
    assert window.template_registry.get_active().id == BUILTIN_TEMPLATE.id
    assert window.report_state.template.id == BUILTIN_TEMPLATE.id


def test_delete_template_cancel_keeps_everything(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(window, path)

    monkeypatch.setattr(
        "ui.main_window.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.No,
    )

    window._delete_template(definition.id)

    assert path.exists()
    assert window.template_registry.get(definition.id) == definition
    assert window.template_registry.get_active().id == definition.id


def test_delete_template_ignores_builtin(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    monkeypatch.setattr(
        "ui.main_window.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.Yes,
    )

    window._delete_template(BUILTIN_TEMPLATE.id)

    assert window.template_registry.get_active().id == BUILTIN_TEMPLATE.id
