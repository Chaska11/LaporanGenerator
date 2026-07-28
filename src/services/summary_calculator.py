from models.activity_record import ActivityRecord

# Same category fields as the Word template's 5 numeric columns.
CATEGORY_FIELDS = (
    "resep_individual",
    "unit_dose_dispensing",
    "monitoring_suhu_kelembaban",
    "serah_terima_narkotika",
    "terima_simpan_fpo",
)


class SummaryCalculator:
    def calculate(self, records: list[ActivityRecord]) -> dict[str, int]:
        totals = dict.fromkeys(CATEGORY_FIELDS, 0)

        for record in records:
            for field_name in CATEGORY_FIELDS:
                totals[field_name] += getattr(record, field_name)

        return totals
