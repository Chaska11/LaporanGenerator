from models.activity_record import ActivityRecord
from utils.constants import CATEGORY_FIELDS


class SummaryCalculator:
    def calculate(self, records: list[ActivityRecord]) -> dict[str, int]:
        totals = dict.fromkeys(CATEGORY_FIELDS, 0)

        for record in records:
            # Blocked rows (holiday / leave) carry no real activity counts,
            # so their hidden values must not leak into the TOTAL.
            if record.holiday_name or record.leave_type:
                continue
            for field_name in CATEGORY_FIELDS:
                totals[field_name] += getattr(record, field_name)

        return totals
