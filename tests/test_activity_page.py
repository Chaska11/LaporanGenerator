from datetime import date

from models.activity_record import ActivityRecord
from ui.pages.activity_page import ActivityPage


def _make_page(qapp) -> ActivityPage:
    return ActivityPage()


def _record(value: int = 0) -> ActivityRecord:
    return ActivityRecord(date=date(2026, 7, 1), day=1, resep_individual=value)


def test_parse_count_accepts_valid_integer(qapp):
    page = _make_page(qapp)
    assert page._parse_count("5") == 5
    assert page._parse_count(" 12 ") == 12


def test_parse_count_empty_means_zero(qapp):
    page = _make_page(qapp)
    assert page._parse_count("") == 0
    assert page._parse_count("   ") == 0


def test_parse_count_rejects_non_integer(qapp):
    page = _make_page(qapp)
    assert page._parse_count("abc") is None
    assert page._parse_count("3.5") is None
    assert page._parse_count("-2") is None
    assert page._parse_count("1,000") is None


def test_item_change_reverts_non_integer(qapp, db, monkeypatch):
    warnings = []
    monkeypatch.setattr(
        "ui.pages.activity_page.QMessageBox.warning",
        lambda *args, **kwargs: warnings.append(args),
    )

    page = _make_page(qapp)
    page.load_records([_record(value=7)])

    page.table.item(0, 1).setText("abc")

    assert page.get_records()[0].resep_individual == 7
    assert page.table.item(0, 1).text() == "7"
    assert warnings


def test_item_change_accepts_valid_integer(qapp, db):
    page = _make_page(qapp)
    page.load_records([_record(value=7)])

    page.table.item(0, 1).setText("12")

    assert page.get_records()[0].resep_individual == 12
    assert page.table.item(0, 1).text() == "12"
