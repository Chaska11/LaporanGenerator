from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from services.activity_planner import ActivityPlanner
from services.app_settings_repository import AppSettingsRepository
from services.document_generator import DocumentGenerator
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from ui.pages.input_page import DATE_COLUMN_INDEX, InputPage
from utils.report_state import ReportState

JANUARY = 0
FEBRUARY = 1


def _make_page() -> InputPage:
    return InputPage(
        EmployeeRepository(),
        SignerRepository(),
        HolidayRepository(),
        LeaveRepository(),
        AppSettingsRepository(),
        ReportState(),
        DocumentGenerator(),
        ActivityPlanner(),
    )


def _select_month(page: InputPage, index: int) -> None:
    page.month_combo.setCurrentIndex(index)
    page.year_spinbox.setValue(date.today().year)


def _table_row_data(page: InputPage, table) -> list[tuple]:
    return [
        (table.item(row, DATE_COLUMN_INDEX).data(Qt.UserRole), table.item(row, 1).text())
        for row in range(table.rowCount())
    ]


def test_add_holiday_autosaves_and_shows_in_table(qapp, db):
    page = _make_page()
    _select_month(page, FEBRUARY)

    page.holiday_start_date_edit.setDate(page.holiday_start_date_edit.minimumDate())
    page.holiday_end_date_edit.setDate(page.holiday_start_date_edit.minimumDate())
    page.holiday_name_edit.setText("Libur Uji")
    page.add_holiday_button.click()

    assert page.holiday_table.rowCount() == 1
    assert HolidayRepository().get_all()[-1].name == "Libur Uji"
    # Auto-saved immediately, no Save button needed.
    assert len(HolidayRepository().get_all()) == 2  # 1 seeded + 1 added


def test_add_leave_autosaves_and_shows_in_table(qapp, db):
    page = _make_page()
    _select_month(page, FEBRUARY)

    page.leave_start_date_edit.setDate(page.leave_start_date_edit.minimumDate())
    page.leave_end_date_edit.setDate(page.leave_start_date_edit.minimumDate())
    page.leave_type_edit.setText("Sakit")
    page.add_leave_button.click()

    assert page.leave_table.rowCount() == 1
    assert LeaveRepository().get_all()[-1].leave_type == "Sakit"
    assert len(LeaveRepository().get_all()) == 2  # 1 seeded + 1 added


def test_date_range_adds_one_row_per_day(qapp, db):
    page = _make_page()
    _select_month(page, FEBRUARY)

    first = date.today().year, 2, 1
    start = page.holiday_start_date_edit.minimumDate()
    page.holiday_start_date_edit.setDate(start)
    page.holiday_end_date_edit.setDate(start.addDays(2))
    page.holiday_name_edit.setText("Rentang Uji")
    page.add_holiday_button.click()

    rows = _table_row_data(page, page.holiday_table)
    assert len(rows) == 3
    assert rows[0][0] == date(*first)
    assert rows[2][0] == date(first[0], first[1], 3)


def test_duplicate_date_is_skipped(qapp, db):
    page = _make_page()
    _select_month(page, FEBRUARY)

    page.holiday_name_edit.setText("Pertama")
    page.add_holiday_button.click()
    assert page.holiday_table.rowCount() == 1

    page.holiday_name_edit.setText("Kedua")
    page.add_holiday_button.click()
    assert page.holiday_table.rowCount() == 1
    assert len(HolidayRepository().get_all()) == 2  # 1 seeded + 1 unique added


def test_period_filter_shows_only_selected_month(qapp, db):
    page = _make_page()
    # Seed data lives in January.
    _select_month(page, JANUARY)
    assert page.holiday_table.rowCount() == 1
    assert page.leave_table.rowCount() == 1

    _select_month(page, FEBRUARY)
    assert page.holiday_table.rowCount() == 0
    assert page.leave_table.rowCount() == 0


def test_remove_selected_entry_deletes_from_database(qapp, db, monkeypatch):
    page = _make_page()
    _select_month(page, JANUARY)

    page.holiday_table.setCurrentCell(0, 0)
    page.remove_holiday_button.click()

    assert page.holiday_table.rowCount() == 0
    assert len(HolidayRepository().get_all()) == 0


def test_reset_entries_deletes_period_rows(qapp, db, monkeypatch):
    monkeypatch.setattr(
        "ui.pages.input_page.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.Yes,
    )
    page = _make_page()
    _select_month(page, JANUARY)

    page.reset_holidays_button.click()

    assert page.holiday_table.rowCount() == 0
    assert len(HolidayRepository().get_all()) == 0


def test_output_folder_comes_from_settings(qapp, db):
    page = _make_page()
    AppSettingsRepository().set_default_output_folder("/tmp/out")

    data = page._get_input_data()
    assert data["output_folder"] == "/tmp/out"


def test_get_input_data_includes_period_entries(qapp, db):
    page = _make_page()
    _select_month(page, JANUARY)

    data = page._get_input_data()
    assert data["month"] == "Januari"
    assert data["year"] == date.today().year
    assert len(data["holidays"]) == 1
    assert len(data["leaves"]) == 1


def test_action_buttons_stay_outside_the_scroll_area(qapp, db):
    from PySide6.QtWidgets import QScrollArea

    page = _make_page()

    ancestors = []
    widget = page.generate_activity_button.parent()
    while widget is not None and widget is not page:
        ancestors.append(widget)
        widget = widget.parent()

    assert not any(isinstance(ancestor, QScrollArea) for ancestor in ancestors)
    assert page.action_bar.isAncestorOf(page.generate_activity_button)

def test_add_holiday_without_label_asks_and_highlights(qapp, db):
    page = _make_page()
    messages: list[str] = []
    page.message_requested.connect(messages.append)

    before = len(HolidayRepository().get_all())
    page.holiday_name_edit.clear()
    page.add_holiday_button.click()

    assert len(HolidayRepository().get_all()) == before
    assert messages == ["Isi keterangan hari libur terlebih dahulu."]
    assert page.holiday_name_edit.styleSheet() != ""

    # Typing clears the red highlight again.
    page.holiday_name_edit.setText("Libur")
    assert page.holiday_name_edit.styleSheet() == ""
