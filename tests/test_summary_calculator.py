from datetime import date

from models.activity_record import ActivityRecord
from services.summary_calculator import SummaryCalculator
from services.template_registry import BUILTIN_TEMPLATE

KEYS = BUILTIN_TEMPLATE.category_keys()
R, UDD, TERIMA, STOK, TROLLY, SUHU = KEYS


def _record(day: int, resep=0, udd=0, terima=0, stok=0, trolly=0, suhu=0) -> ActivityRecord:
    return ActivityRecord(
        date=date(2026, 7, day),
        day=day,
        counts={
            R: resep,
            UDD: udd,
            TERIMA: terima,
            STOK: stok,
            TROLLY: trolly,
            SUHU: suhu,
        },
    )


def test_calculate_sums_all_categories():
    records = [
        _record(1, resep=2, udd=3),
        _record(2, resep=4, terima=1, stok=5, trolly=6, suhu=7),
    ]
    totals = SummaryCalculator().calculate(records)
    assert totals == {
        R: 6,
        UDD: 3,
        TERIMA: 1,
        STOK: 5,
        TROLLY: 6,
        SUHU: 7,
    }


def test_calculate_empty_records():
    totals = SummaryCalculator().calculate([])
    assert totals == {
        R: 0,
        UDD: 0,
        TERIMA: 0,
        STOK: 0,
        TROLLY: 0,
        SUHU: 0,
    }


def test_calculate_excludes_holiday_rows():
    records = [
        _record(1, resep=2, udd=3),
        _record(2, resep=4, terima=1),
    ]
    records[1].holiday_name = "Hari Raya"

    totals = SummaryCalculator().calculate(records)

    assert totals[R] == 2
    assert totals[UDD] == 3
    assert totals[TERIMA] == 0
    assert totals[STOK] == 0


def test_calculate_excludes_leave_rows():
    records = [
        _record(1, resep=2),
        _record(2, resep=4),
    ]
    records[1].leave_type = "Cuti"

    totals = SummaryCalculator().calculate(records)

    assert totals[R] == 2


def test_calculate_with_custom_keys_only():
    records = [_record(1, resep=2, udd=3)]
    totals = SummaryCalculator().calculate(records, category_keys=[R])

    assert totals == {R: 2}
