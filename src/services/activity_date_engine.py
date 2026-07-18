import calendar
from datetime import date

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


class ActivityDateEngine:
    """Generates the list of calendar dates for a given month and year."""

    def generate_dates(self, month: str, year: int) -> list[date]:
        """Return every date in the given month, in order (day 1 to the last day)."""
        # Convert the Indonesian month name into its numeric month index (1-12).
        try:
            month_number = MONTHS.index(month) + 1
        except ValueError:
            raise ValueError(f"Nama bulan tidak valid: {month}")

        _, days_in_month = calendar.monthrange(year, month_number)

        return [date(year, month_number, day) for day in range(1, days_in_month + 1)]