from datetime import date

import pytest

from models.activity_record import ActivityRecord
from services.activity_date_engine import ActivityDateEngine


def test_generate_dates_regular_month():
    dates = ActivityDateEngine().generate_dates("April", 2026)
    assert len(dates) == 30
    assert dates[0] == date(2026, 4, 1)
    assert dates[-1] == date(2026, 4, 30)


def test_generate_dates_february_leap_year():
    dates = ActivityDateEngine().generate_dates("Februari", 2024)
    assert len(dates) == 29


def test_generate_dates_february_non_leap_year():
    dates = ActivityDateEngine().generate_dates("Februari", 2025)
    assert len(dates) == 28


def test_generate_dates_december():
    dates = ActivityDateEngine().generate_dates("Desember", 2026)
    assert len(dates) == 31
    assert dates[-1] == date(2026, 12, 31)


def test_generate_dates_invalid_month():
    with pytest.raises(ValueError):
        ActivityDateEngine().generate_dates("BulanBogus", 2026)


def test_build_activity_records():
    records = ActivityDateEngine().build_activity_records("Juli", 2026)
    assert len(records) == 31
    assert isinstance(records[0], ActivityRecord)
    assert records[0].date == date(2026, 7, 1)
    assert records[0].day == 1
    assert records[-1].day == 31
