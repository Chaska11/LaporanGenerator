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

        # Pipeline order below reflects the project's activity priority rule:
        # Leave > Shift > Holiday > regular workday. Each engine overwrites
        # record.activity when its own condition matches, so later steps
        # take precedence over earlier ones for the same date.

        # Holiday runs first because it represents the baseline calendar
        # state (a day is a holiday or not) before any staffing decision.
        records = self.holiday_engine.apply(records, data["holidays"])

        # Leave runs next: an employee on leave does not perform regular
        # duty, so leave status must override the plain holiday marking.
        records = self.leave_engine.apply(records, data["leaves"])

        # Shift runs last because staff can still be scheduled to work on
        # a holiday, and an assigned shift is the most specific/authoritative
        # activity for that date.
        records = self.shift_engine.apply(records, data["shifts"])

        return records
