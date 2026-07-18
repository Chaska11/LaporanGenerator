from datetime import date

from models.activity_record import ActivityRecord

HOLIDAYS = {
    date(2026, 1, 1): "Libur Nasional",
}


class HolidayEngine:
    def apply(self, records: list[ActivityRecord]) -> list[ActivityRecord]:
        for record in records:
            if record.date in HOLIDAYS:
                record.activity = HOLIDAYS[record.date]

        return records