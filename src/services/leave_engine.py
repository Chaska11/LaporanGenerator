from datetime import date

from models.activity_record import ActivityRecord

LEAVES = {
    date(2026, 1, 5): "Cuti",
}


class LeaveEngine:
    def apply(self, records: list[ActivityRecord]) -> list[ActivityRecord]:
        for record in records:
            if record.date in LEAVES:
                record.activity = LEAVES[record.date]

        return records