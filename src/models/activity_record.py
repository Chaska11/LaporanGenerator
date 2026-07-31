from dataclasses import dataclass
from datetime import date


@dataclass(slots=True)
class ActivityRecord:
    date: date
    day: int

    # Ditulis khusus oleh HolidayEngine/LeaveEngine, dipakai ActivityPage
    # untuk menampilkan baris "blocked" (merge + warna).
    holiday_name: str = ""
    leave_type: str = ""

    # Jumlah kegiatan per kategori (sesuai kolom tabel pada template resmi).
    resep_individual: int = 0
    unit_dose_dispensing: int = 0
    menerima_menyimpan_perbekalan: int = 0
    cek_stok_narkotika_oot: int = 0
    monitoring_trolly_emergency: int = 0
    monitoring_suhu_kelembaban: int = 0
