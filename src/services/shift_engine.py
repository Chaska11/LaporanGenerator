from datetime import date

from models.activity_record import ActivityRecord

SHIFTS = {
    date(2026, 1, 8): "Shift Pagi",
    date(2026, 1, 15): "Shift Siang",
    date(2026, 1, 22): "Shift Malam",
}


class ShiftEngine:
    def apply(self, records: list[ActivityRecord]) -> list[ActivityRecord]:
        for record in records:
            if record.date in SHIFTS:
                record.activity = SHIFTS[record.date]

        return records