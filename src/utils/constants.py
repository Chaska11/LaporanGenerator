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
    3: "menerima_menyimpan_perbekalan",
    4: "cek_stok_narkotika_oot",
    5: "monitoring_trolly_emergency",
    6: "monitoring_suhu_kelembaban",
}

CATEGORY_FIELDS = tuple(CATEGORY_COLUMNS.values())

# Quarter number -> uppercase Roman numeral (official SKP notation).
QUARTER_ROMAN = {
    1: "I",
    2: "II",
    3: "III",
    4: "IV",
}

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

