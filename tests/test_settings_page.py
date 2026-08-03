from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from ui.pages.settings_page import SettingsPage


def _make_page(monkeypatch) -> SettingsPage:
    monkeypatch.setattr("ui.pages.settings_page.QMessageBox.information", lambda *args, **kwargs: None)
    return SettingsPage(
        EmployeeRepository(),
        SignerRepository(),
        HolidayRepository(),
        LeaveRepository(),
        AppSettingsRepository(),
    )


def test_settings_page_loads_seeded_data(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)
    assert page.employee_table.rowCount() == 1
    assert page.signer_table.rowCount() == 1
    assert page.holiday_table.rowCount() == 1
    assert page.leave_table.rowCount() == 1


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


def test_duplicate_holiday_date_is_skipped(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)

    page.holiday_name_edit.setText("Libur Nasional")
    page.holiday_start_date_edit.setDate(page.holiday_start_date_edit.date())
    page.holiday_end_date_edit.setDate(page.holiday_start_date_edit.date())
    page._add_holiday()
    assert page.holiday_table.rowCount() == 2  # 1 seeded + 1 added

    page.holiday_name_edit.setText("Libur Lain")
    page._add_holiday()
    assert page.holiday_table.rowCount() == 2  # duplicate date skipped


def test_duplicate_leave_date_is_skipped(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)

    page.leave_type_edit.setText("Cuti")
    page.leave_start_date_edit.setDate(page.leave_start_date_edit.date())
    page.leave_end_date_edit.setDate(page.leave_start_date_edit.date())
    page._add_leave()
    assert page.leave_table.rowCount() == 2  # 1 seeded + 1 added

    page.leave_type_edit.setText("Sakit")
    page._add_leave()
    assert page.leave_table.rowCount() == 2  # duplicate date skipped
