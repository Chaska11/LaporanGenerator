from models.activity_record import ActivityRecord
from services.template_registry import BUILTIN_TEMPLATE


class SummaryCalculator:
    def calculate(
        self,
        records: list[ActivityRecord],
        category_keys: list[str] | tuple[str, ...] | None = None,
    ) -> dict[str, int]:
        if category_keys is None:
            category_keys = BUILTIN_TEMPLATE.category_keys()

        totals = dict.fromkeys(category_keys, 0)

        for record in records:
            # Blocked rows (holiday / leave) carry no real activity counts,
            # so their hidden values must not leak into the TOTAL.
            if record.holiday_name or record.leave_type:
                continue
            for key in category_keys:
                totals[key] += record.counts.get(key, 0)

        return totals
