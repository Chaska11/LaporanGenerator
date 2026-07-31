import calendar
from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QLabel,
    QVBoxLayout,
)

from utils.constants import DAY_NAMES, MONTHS

DAYS_PER_ROW = 7


class MultiDateDialog(QDialog):
    """Lets the user tick any combination of days (not necessarily
    consecutive) within a single month, e.g. day 9 and day 31 together."""

    def __init__(self, year: int, month_number: int, parent=None) -> None:
        super().__init__(parent)

        month_name = MONTHS[month_number - 1]
        self.setWindowTitle(f"Pilih Tanggal — {month_name} {year}")

        self._year = year
        self._month_number = month_number
        self._checkboxes: dict[int, QCheckBox] = {}

        layout = QVBoxLayout(self)

        grid = QGridLayout()
        grid.setSpacing(6)

        first_weekday = calendar.monthrange(year, month_number)[0]  # 0 = Monday ... 6 = Sunday
        for column, day_name in enumerate(DAY_NAMES):
            header = QLabel(day_name)
            header.setAlignment(Qt.AlignCenter)
            header.setProperty("role", "hint")
            grid.addWidget(header, 0, column)

        days_in_month = calendar.monthrange(year, month_number)[1]
        row_offset = 1
        for day in range(1, days_in_month + 1):
            checkbox = QCheckBox(str(day))
            checkbox.setCursor(Qt.PointingHandCursor)
            self._checkboxes[day] = checkbox

            absolute_position = first_weekday + (day - 1)
            row, column = row_offset + absolute_position // DAYS_PER_ROW, absolute_position % DAYS_PER_ROW
            grid.addWidget(checkbox, row, column)

        layout.addLayout(grid)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def selected_dates(self) -> list[date]:
        return sorted(
            date(self._year, self._month_number, day)
            for day, checkbox in self._checkboxes.items()
            if checkbox.isChecked()
        )
