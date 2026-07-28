from models.activity_record import ActivityRecord
from models.holiday import Holiday


class HolidayEngine:
    def apply(self, records: list[ActivityRecord], holidays: list[Holiday]) -> list[ActivityRecord]:
        holiday_names = {holiday.date: holiday.name for holiday in holidays}

        for record in records:
            if record.date in holiday_names:
                record.holiday_name = holiday_names[record.date]

        return records
