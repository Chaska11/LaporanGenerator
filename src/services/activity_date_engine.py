import calendar
from datetime import date

from models.activity_record import ActivityRecord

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

# Indexed by date.weekday() (0 = Monday ... 6 = Sunday).
DAY_NAMES_ID = (
    "Senin",
    "Selasa",
    "Rabu",
    "Kamis",
    "Jumat",
    "Sabtu",
    "Minggu",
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

    def build_activity_records(self, month: str, year: int) -> list[ActivityRecord]:
        """Return one ActivityRecord per date in the given month, in order."""
        dates = self.generate_dates(month, year)

        return [
            ActivityRecord(
                date=activity_date,
                day=activity_date.day,
                day_name=DAY_NAMES_ID[activity_date.weekday()],
                activity="",
            )
            for activity_date in dates
        ]
