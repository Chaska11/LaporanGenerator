from datetime import date

from models.activity_record import ActivityRecord
from services.summary_calculator import SummaryCalculator


def _record(day: int, resep=0, udd=0, terima=0, stok=0, trolly=0, suhu=0) -> ActivityRecord:
    return ActivityRecord(
        date=date(2026, 7, day),
        day=day,
        resep_individual=resep,
        unit_dose_dispensing=udd,
        menerima_menyimpan_perbekalan=terima,
        cek_stok_narkotika_oot=stok,
        monitoring_trolly_emergency=trolly,
        monitoring_suhu_kelembaban=suhu,
    )


def test_calculate_sums_all_categories():
    records = [
        _record(1, resep=2, udd=3),
        _record(2, resep=4, terima=1, stok=5, trolly=6, suhu=7),
    ]
    totals = SummaryCalculator().calculate(records)
    assert totals == {
        "resep_individual": 6,
        "unit_dose_dispensing": 3,
        "menerima_menyimpan_perbekalan": 1,
        "cek_stok_narkotika_oot": 5,
        "monitoring_trolly_emergency": 6,
        "monitoring_suhu_kelembaban": 7,
    }


def test_calculate_empty_records():
    totals = SummaryCalculator().calculate([])
    assert totals == {
        "resep_individual": 0,
        "unit_dose_dispensing": 0,
        "menerima_menyimpan_perbekalan": 0,
        "cek_stok_narkotika_oot": 0,
        "monitoring_trolly_emergency": 0,
        "monitoring_suhu_kelembaban": 0,
    }


def test_calculate_excludes_holiday_rows():
    records = [
        _record(1, resep=2, udd=3),
        _record(2, resep=4, terima=1),
    ]
    records[1].holiday_name = "Hari Raya"

    totals = SummaryCalculator().calculate(records)

    assert totals["resep_individual"] == 2
    assert totals["unit_dose_dispensing"] == 3
    assert totals["menerima_menyimpan_perbekalan"] == 0
    assert totals["cek_stok_narkotika_oot"] == 0


def test_calculate_excludes_leave_rows():
    records = [
        _record(1, resep=2),
        _record(2, resep=4),
    ]
    records[1].leave_type = "Cuti"

    totals = SummaryCalculator().calculate(records)

    assert totals["resep_individual"] == 2
