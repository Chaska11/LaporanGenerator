from pathlib import Path

from docx import Document
from PySide6.QtCore import Qt

from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.signer_repository import SignerRepository
from services.template_registry import (
    BUILTIN_TEMPLATE,
    build_imported_definition,
    detect_template,
)
from ui.pages.settings_page import SettingsPage


def _make_page(monkeypatch) -> SettingsPage:
    monkeypatch.setattr("ui.pages.settings_page.QMessageBox.information", lambda *args, **kwargs: None)
    return SettingsPage(
        EmployeeRepository(),
        SignerRepository(),
        AppSettingsRepository(),
    )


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


def _register_imported_template(page: SettingsPage, path: Path):
    detection = detect_template(path)
    selected = [(column.column_index, column.key) for column in detection.columns]
    definition = build_imported_definition(path, "Template Uji", detection, selected)
    page.template_registry.save_imported(definition)
    page.refresh_templates()
    return definition


def _select_template_row(page: SettingsPage, template_id: str) -> None:
    for row in range(page.template_table.rowCount()):
        item = page.template_table.item(row, 0)
        if item.data(Qt.UserRole) == template_id:
            page.template_table.setCurrentCell(row, 0)
            return


def test_settings_page_loads_seeded_data(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)
    assert page.employee_table.rowCount() == 1
    assert page.signer_table.rowCount() == 1
    # Built-in templates listed; nothing imported yet.
    assert page.template_table.rowCount() >= 1
    assert page.template_table.item(0, 0).data(Qt.UserRole) == BUILTIN_TEMPLATE.id
    assert page.template_table.item(0, 2).text() == "Aktif"


def test_settings_page_save_persists_employee(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)

    page.employee_name_edit.setText("Test User, Apt.")
    page.employee_nip_edit.setText("123")
    page.employee_rank_edit.setText("Penata")
    page.employee_group_edit.setText("III/b")
    page.employee_position_edit.setText("Apoteker")
    page._add_employee()
    assert page.employee_table.rowCount() == 2

    page._on_save_settings()

    employees = EmployeeRepository().get_all()
    assert len(employees) == 2
    assert any(employee.name == "Test User, Apt." for employee in employees)


def test_settings_page_save_persists_default_folder(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)

    page.default_folder_edit.setText("/tmp/default-out")
    page._on_save_settings()

    assert AppSettingsRepository().get_default_output_folder() == "/tmp/default-out"


def test_master_cells_are_editable_and_mark_dirty(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)
    # Opening Settings must not mark the page dirty.
    assert not page.is_dirty()

    name_item = page.employee_table.item(0, 0)
    assert name_item.flags() & Qt.ItemIsEditable
    name_item.setText("Nama Terkoreksi, Apt.")
    assert page.is_dirty()

    signer_item = page.signer_table.item(0, 1)  # Jabatan
    assert signer_item.flags() & Qt.ItemIsEditable
    signer_item.setText("Jabatan Terkoreksi")
    assert page.is_dirty()

# Corrected values are persisted on save.
    page._on_save_settings()
    saved = EmployeeRepository().get_all()
    assert any(employee.name == "Nama Terkoreksi, Apt." for employee in saved)


def test_copy_builtin_creates_imported_template(qapp, db, monkeypatch, tmp_path):
    page = _make_page(monkeypatch)
    before = page.template_table.rowCount()

    _select_template_row(page, BUILTIN_TEMPLATE.id)
    page.copy_template_button.click()

    imported = []
    try:
        assert page.template_table.rowCount() == before + 1
        copies = page.template_registry.all()
        imported = [template for template in copies if template.id.startswith("imported_")]
        assert len(imported) == 1
        assert imported[0].name == f"Salinan {BUILTIN_TEMPLATE.name}"
        assert imported[0].template_path.exists()
        # Copy must not become active.
        assert page.template_registry.get_active().id == BUILTIN_TEMPLATE.id
    finally:
        # duplicate() writes the copy next to the built-in source inside the
        # repo's templates/ dir; remove it so the working tree stays clean.
        for template in imported:
            if template.template_path.exists():
                template.template_path.unlink()


def test_copy_imported_creates_second_imported_template(qapp, db, monkeypatch, tmp_path):
    page = _make_page(monkeypatch)
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(page, path)
    before = page.template_table.rowCount()

    _select_template_row(page, definition.id)
    page.copy_template_button.click()

    assert page.template_table.rowCount() == before + 1
    imported = [template for template in page.template_registry.all() if template.id.startswith("imported_")]
    assert len(imported) == 2


def test_delete_button_state_follows_selected_template(qapp, db, monkeypatch, tmp_path):
    page = _make_page(monkeypatch)
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(page, path)

    _select_template_row(page, BUILTIN_TEMPLATE.id)
    assert not page.delete_template_button.isEnabled()
    assert page.copy_template_button.isEnabled()

    _select_template_row(page, definition.id)
    assert page.delete_template_button.isEnabled()


def test_settings_delete_button_emits_signal(qapp, db, monkeypatch, tmp_path):
    page = _make_page(monkeypatch)
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(page, path)

    emitted = []
    page.delete_template_requested.connect(emitted.append)

    _select_template_row(page, definition.id)
    page.delete_template_button.click()

    assert emitted == [definition.id]


def test_extract_template_copies_docx(qapp, db, monkeypatch, tmp_path):
    page = _make_page(monkeypatch)
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    definition = _register_imported_template(page, path)

    target_dir = tmp_path / "export"
    target_dir.mkdir()
    monkeypatch.setattr(
        "ui.pages.settings_page.QFileDialog.getExistingDirectory",
        lambda *args, **kwargs: str(target_dir),
    )
    monkeypatch.setattr(
        "ui.pages.settings_page.QMessageBox.information",
        lambda *args, **kwargs: None,
    )

    _select_template_row(page, definition.id)
    page.extract_template_button.click()

    assert (target_dir / "template_uji.docx").exists()

def test_save_shows_inline_feedback_without_modal(qapp, db, monkeypatch):
    info_calls: list[tuple] = []
    monkeypatch.setattr(
        "ui.pages.settings_page.QMessageBox.information",
        lambda *args, **kwargs: info_calls.append(args),
    )
    page = SettingsPage(
        EmployeeRepository(),
        SignerRepository(),
        AppSettingsRepository(),
    )

    page._mark_dirty()
    assert not page.unsaved_label.isHidden()

    page._on_save_settings()

    assert not page.is_dirty()
    assert page.unsaved_label.isHidden()
    assert not page.saved_label.isHidden()
    assert info_calls == []  # non-blocking: no modal after saving

def test_activate_template_button_switches_active_template(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)
    activated: list[str] = []
    page.template_activated.connect(activated.append)

    _select_template_row(page, BUILTIN_TEMPLATE.id)
    page.copy_template_button.click()
    copied = next(t for t in page.template_registry.all() if t.id != BUILTIN_TEMPLATE.id)
    assert page.template_registry.get_active().id == BUILTIN_TEMPLATE.id

    _select_template_row(page, copied.id)
    assert page.activate_template_button.isEnabled()
    page.activate_template_button.click()

    assert page.template_registry.get_active().id == copied.id
    assert activated == [copied.id]

    for row in range(page.template_table.rowCount()):
        item = page.template_table.item(row, 0)
        if item.data(Qt.UserRole) == copied.id:
            assert page.template_table.item(row, 2).text() == "Aktif"
