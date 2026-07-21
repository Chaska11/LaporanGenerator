from models.activity_record import ActivityRecord
from models.shift import Shift


class ShiftEngine:
    def apply(self, records: list[ActivityRecord], shifts: list[Shift]) -> list[ActivityRecord]:
        shift_names = {shift.date: shift.shift_name for shift in shifts}

        for record in records:
            if record.date in shift_names:
                record.activity = shift_names[record.date]

        return records
