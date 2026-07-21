from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class ActivityRecord:
    date: date
    day: int
    day_name: str
    activity: str = ""
    notes: str = ""

    # Jumlah kegiatan per kategori (sesuai kolom tabel pada template resmi).
    resep_individual: int = 0
    unit_dose_dispensing: int = 0
    monitoring_suhu_kelembaban: int = 0
    serah_terima_narkotika: int = 0
    terima_simpan_fpo: int = 0
