from models.activity_record import ActivityRecord
from models.leave import Leave


class LeaveEngine:
    def apply(self, records: list[ActivityRecord], leaves: list[Leave]) -> list[ActivityRecord]:
        leave_types = {leave.date: leave.leave_type for leave in leaves}

        for record in records:
            if record.date in leave_types:
                record.leave_type = leave_types[record.date]

        return records
