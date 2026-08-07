"""Shared application constants (single source of truth)."""

APP_NAME = "Laporan Generator"
APP_VERSION = "2.0.0"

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

