from models.activity_record import ActivityRecord
from models.input_data import InputData
from services.activity_date_engine import ActivityDateEngine
from services.holiday_engine import HolidayEngine
from services.leave_engine import LeaveEngine


class ActivityPlanner:
    def __init__(self) -> None:
        self.activity_date_engine = ActivityDateEngine()
        self.holiday_engine = HolidayEngine()
        self.leave_engine = LeaveEngine()

    def build(self, data: InputData) -> list[ActivityRecord]:
        records = self.activity_date_engine.build_activity_records(data["month"], data["year"])

        # Leave status must override the plain holiday marking: an employee
        # on leave does not perform regular duty on that date.
        records = self.holiday_engine.apply(records, data["holidays"])
        records = self.leave_engine.apply(records, data["leaves"])

        return records
