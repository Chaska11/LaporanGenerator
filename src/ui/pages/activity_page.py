from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.activity_record import ActivityRecord

DATE_COLUMN_INDEX = 0
DAY_COLUMN_INDEX = 1
ACTIVITY_COLUMN_INDEX = 2
NOTES_COLUMN_INDEX = 3

# Maps each category column index to the matching ActivityRecord field.
CATEGORY_COLUMNS = {
    4: "resep_individual",
    5: "unit_dose_dispensing",
    6: "monitoring_suhu_kelembaban",
    7: "serah_terima_narkotika",
    8: "terima_simpan_fpo",
}

COLUMN_HEADERS = (
    "Tanggal",
    "Hari",
    "Aktivitas",
    "Keterangan",
    "Resep Individual",
    "Unit Dose Dispensing",
    "Monitoring Suhu & Kelembaban",
    "Serah Terima Narkotika Psikotropika",
    "Terima & Simpan FPO",
)


class ActivityPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)

        title = QLabel("Aktivitas Bulanan")
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(len(COLUMN_HEADERS))
        self.table.setHorizontalHeaderLabels(COLUMN_HEADERS)
        self.table.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.table)

        self._records: list[ActivityRecord] = []

    def load_records(self, records: list[ActivityRecord]) -> None:
        self._records = records

        self.table.blockSignals(True)
        self.table.setRowCount(0)
        self.table.setRowCount(len(records))

        for row, record in enumerate(records):
            self.table.setItem(row, DATE_COLUMN_INDEX, self._read_only_item(str(record.day)))
            self.table.setItem(row, DAY_COLUMN_INDEX, self._read_only_item(record.day_name))
            self.table.setItem(row, ACTIVITY_COLUMN_INDEX, QTableWidgetItem(record.activity))
            self.table.setItem(row, NOTES_COLUMN_INDEX, QTableWidgetItem(record.notes))

            for column_index, field_name in CATEGORY_COLUMNS.items():
                value = getattr(record, field_name)
                self.table.setItem(row, column_index, QTableWidgetItem(str(value)))
        self.table.blockSignals(False)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        record = self._records[item.row()]
        column = item.column()

        if column == ACTIVITY_COLUMN_INDEX:
            record.activity = item.text()
        elif column == NOTES_COLUMN_INDEX:
            record.notes = item.text()
        elif column in CATEGORY_COLUMNS:
            setattr(record, CATEGORY_COLUMNS[column], self._parse_count(item.text()))

    def _parse_count(self, text: str) -> int:
        try:
            return int(text)
        except ValueError:
            return 0

    def get_records(self) -> list[ActivityRecord]:
        return self._records

    def _read_only_item(self, text: str) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        return item
