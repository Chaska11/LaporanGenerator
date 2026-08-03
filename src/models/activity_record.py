from dataclasses import dataclass, field
from datetime import date


@dataclass(slots=True)
class ActivityRecord:
    date: date
    day: int

    # Ditulis khusus oleh HolidayEngine/LeaveEngine, dipakai ActivityPage
    # untuk menampilkan baris "blocked" (merge + warna).
    holiday_name: str = ""
    leave_type: str = ""

    # Jumlah kegiatan per kategori. Kunci diambil dari template yang sedang
    # aktif (TemplateDefinition.categories), sehingga kolom dapat berbeda
    # antara satu template dengan template lain.
    counts: dict[str, int] = field(default_factory=dict)
