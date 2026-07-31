from datetime import date

from models.activity_record import ActivityRecord
from services.summary_calculator import SummaryCalculator


def _record(day: int, resep=0, udd=0, suhu=0, narkotika=0, fpo=0) -> ActivityRecord:
    return ActivityRecord(
        date=date(2026, 7, day),
        day=day,
        resep_individual=resep,
        unit_dose_dispensing=udd,
        monitoring_suhu_kelembaban=suhu,
        serah_terima_narkotika=narkotika,
        terima_simpan_fpo=fpo,
    )


def test_calculate_sums_all_categories():
    records = [
        _record(1, resep=2, udd=3),
        _record(2, resep=4, suhu=1, narkotika=5, fpo=7),
    ]
    totals = SummaryCalculator().calculate(records)
    assert totals == {
        "resep_individual": 6,
        "unit_dose_dispensing": 3,
        "monitoring_suhu_kelembaban": 1,
        "serah_terima_narkotika": 5,
        "terima_simpan_fpo": 7,
    }


def test_calculate_empty_records():
    totals = SummaryCalculator().calculate([])
    assert totals == {
        "resep_individual": 0,
        "unit_dose_dispensing": 0,
        "monitoring_suhu_kelembaban": 0,
        "serah_terima_narkotika": 0,
        "terima_simpan_fpo": 0,
    }
