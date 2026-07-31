from datetime import date

from models.holiday import Holiday
from models.input_data import InputData
from models.leave import Leave
from services.activity_planner import ActivityPlanner


def _data(**overrides) -> InputData:
    base: InputData = {
        "month": "Juli",
        "year": 2026,
        "document_number": "",
        "output_folder": "/tmp",
        "holidays": [],
        "leaves": [],
        "signer_name": "",
        "signer_position": "",
        "signer_rank": "",
        "signer_nip": "",
        "employee_name": "",
        "employee_nip": "",
        "employee_rank": "",
        "employee_group": "",
        "employee_position": "",
        "quarter": 3,
        "signing_date": "",
    }
    base.update(overrides)
    return base


def test_build_returns_one_record_per_day():
    records = ActivityPlanner().build(_data())
    assert len(records) == 31
    assert records[0].date == date(2026, 7, 1)


def test_build_marks_holiday_and_leave():
    data = _data(
        holidays=[Holiday(date=date(2026, 7, 17), name="Hari Raya")],
        leaves=[Leave(date=date(2026, 7, 20), leave_type="Cuti")],
    )
    records = ActivityPlanner().build(data)
    by_day = {record.day: record for record in records}
    assert by_day[17].holiday_name == "Hari Raya"
    assert by_day[20].leave_type == "Cuti"
    assert by_day[17].leave_type == ""
