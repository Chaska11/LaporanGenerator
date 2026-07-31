from datetime import date

from models.activity_record import ActivityRecord
from models.holiday import Holiday
from models.leave import Leave
from services.holiday_engine import HolidayEngine
from services.leave_engine import LeaveEngine


def _records() -> list[ActivityRecord]:
    return [
        ActivityRecord(date=date(2026, 7, 1), day=1),
        ActivityRecord(date=date(2026, 7, 2), day=2),
    ]


def test_holiday_engine_marks_matching_dates():
    records = HolidayEngine().apply(_records(), [Holiday(date=date(2026, 7, 1), name="Libur Nasional")])
    assert records[0].holiday_name == "Libur Nasional"
    assert records[1].holiday_name == ""


def test_leave_engine_marks_matching_dates():
    records = LeaveEngine().apply(_records(), [Leave(date=date(2026, 7, 2), leave_type="Cuti")])
    assert records[0].leave_type == ""
    assert records[1].leave_type == "Cuti"
