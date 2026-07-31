"""Shared application constants (single source of truth)."""

MONTHS = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)

# Activity table column index -> ActivityRecord field name.
# Column 0 (TGL) is pre-filled by the template and never written to.
CATEGORY_COLUMNS = {
    1: "resep_individual",
    2: "unit_dose_dispensing",
    3: "monitoring_suhu_kelembaban",
    4: "serah_terima_narkotika",
    5: "terima_simpan_fpo",
}

CATEGORY_FIELDS = tuple(CATEGORY_COLUMNS.values())

# Indexed by date.weekday() (0 = Monday ... 6 = Sunday).
DAY_NAMES = (
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
)

