from models.activity_record import ActivityRecord
from models.input_data import InputData
from services.activity_date_engine import ActivityDateEngine
from services.holiday_engine import HolidayEngine
from services.leave_engine import LeaveEngine
from services.shift_engine import ShiftEngine


class ActivityPlanner:
    def __init__(self) -> None:
        self.activity_date_engine = ActivityDateEngine()
        self.holiday_engine = HolidayEngine()
        self.leave_engine = LeaveEngine()
        self.shift_engine = ShiftEngine()

    def build(self, data: InputData) -> list[ActivityRecord]:
        records = self.activity_date_engine.build_activity_records(data["month"], data["year"])
        records = self.holiday_engine.apply(records)
        records = self.leave_engine.apply(records)
        records = self.shift_engine.apply(records)

        return records