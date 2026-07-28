import calendar
from datetime import date

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QGridLayout,
    QVBoxLayout,
)

DAYS_PER_ROW = 7


class MultiDateDialog(QDialog):
    """Lets the user tick any combination of days (not necessarily
    consecutive) within a single month, e.g. day 9 and day 31 together."""

    def __init__(self, year: int, month_number: int, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Pilih Tanggal")

        self._year = year
        self._month_number = month_number
        self._checkboxes: dict[int, QCheckBox] = {}

        layout = QVBoxLayout(self)

        grid = QGridLayout()
        days_in_month = calendar.monthrange(year, month_number)[1]
        for day in range(1, days_in_month + 1):
            checkbox = QCheckBox(str(day))
            self._checkboxes[day] = checkbox
            row, column = divmod(day - 1, DAYS_PER_ROW)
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
