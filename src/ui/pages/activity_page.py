from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QMessageBox,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.activity_record import ActivityRecord
from services.summary_calculator import SummaryCalculator
from ui.widgets.page_header import PageHeader
from utils.constants import CATEGORY_COLUMNS

DATE_COLUMN_INDEX = 0

FIRST_CATEGORY_COLUMN = min(CATEGORY_COLUMNS)
CATEGORY_COLUMN_COUNT = len(CATEGORY_COLUMNS)

# Short labels for readability; full template wording kept as tooltip.
COLUMN_HEADERS = (
    "TGL",
    "Resep Individual",
    "UDD",
    "Terima & Simpan Perbekalan",
    "Cek Stok Narkotika & OOT",
    "Trolly Emergency",
    "Monitoring Suhu",
)
COLUMN_TOOLTIPS = (
    "TGL",
    "RESEP INDIVIDUAL",
    "UNIT DOSE DISPENSING",
    "MENERIMA DAN MENYIMPAN PERBEKALAN FARMASI",
    "CEK STOK NARKOTIKA, PSIKOTROPIKA, DAN OOT",
    "PENGGANTIAN DAN MONITORING TROLLY EMERGENCY",
    "MONITORING SUHU DAN KELEMBAPAN",
)

# Saturday/Sunday index per Python's date.weekday() (5 = Sat, 6 = Sun).
WEEKEND_WEEKDAYS = (5, 6)

# All colors are explicit (not left to the OS theme/palette), so text
# stays readable regardless of light/dark mode on the user's computer.
NORMAL_TEXT_COLOR = QColor("#000000")
BASE_ROW_COLOR = QColor("#FFFFFF")
ALTERNATE_ROW_COLOR = QColor("#EFEFEF")
WEEKEND_BACKGROUND_COLOR = QColor("#D8E1EF")
BLOCKED_BACKGROUND_COLOR = QColor("#3D5A80")  # soft dark blue
BLOCKED_TEXT_COLOR = QColor("#FFFFFF")
TOTAL_BACKGROUND_COLOR = QColor("#D9D9D9")  # medium gray, distinct from data rows


class ArrowKeyNavigationDelegate(QStyledItemDelegate):
    """Commits the current edit and moves to the next cell on arrow keys,
    instead of requiring Enter first."""

    ARROW_KEY_OFFSETS = {
        Qt.Key_Left: (0, -1),
        Qt.Key_Right: (0, 1),
        Qt.Key_Up: (-1, 0),
        Qt.Key_Down: (1, 0),
    }

    def eventFilter(self, editor, event) -> bool:
        if event.type() == QEvent.KeyPress and event.key() in self.ARROW_KEY_OFFSETS:
            table = self.parent()
            current = table.currentIndex()
            row_offset, column_offset = self.ARROW_KEY_OFFSETS[event.key()]
            target_row = current.row() + row_offset
            target_column = current.column() + column_offset

            self.commitData.emit(editor)
            self.closeEditor.emit(editor)

            if 0 <= target_row < table.rowCount() and 0 <= target_column < table.columnCount():
                table.setCurrentCell(target_row, target_column)
            return True

        return super().eventFilter(editor, event)


class ActivityPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)

        title = PageHeader("Aktivitas Bulanan", "Isi jumlah kegiatan harian. Gunakan tombol panah untuk berpindah sel.")
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setColumnCount(len(COLUMN_HEADERS))
        self.table.setHorizontalHeaderLabels(COLUMN_HEADERS)
        for column, tooltip in enumerate(COLUMN_TOOLTIPS):
            self.table.horizontalHeaderItem(column).setToolTip(tooltip)

        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(
            QAbstractItemView.DoubleClicked
            | QAbstractItemView.EditKeyPressed
            | QAbstractItemView.AnyKeyPressed
        )
        self.table.horizontalHeader().setSectionResizeMode(DATE_COLUMN_INDEX, QHeaderView.ResizeToContents)
        for column_index in CATEGORY_COLUMNS:
            self.table.horizontalHeader().setSectionResizeMode(column_index, QHeaderView.Stretch)

        self.table.itemChanged.connect(self._on_item_changed)
        self.table.setItemDelegate(ArrowKeyNavigationDelegate(self.table))
        layout.addWidget(self.table)

        self._records: list[ActivityRecord] = []
        self.summary_calculator = SummaryCalculator()

    def load_records(self, records: list[ActivityRecord]) -> None:
        self._records = records

        self.table.blockSignals(True)
        self.table.clearSpans()
        self.table.setRowCount(0)
        self.table.setRowCount(len(records) + 1)  # +1 for the live TOTAL row

        for row, record in enumerate(records):
            row_color = ALTERNATE_ROW_COLOR if row % 2 == 1 else BASE_ROW_COLOR
            is_weekend = record.date.weekday() in WEEKEND_WEEKDAYS
            cell_color = WEEKEND_BACKGROUND_COLOR if is_weekend else row_color

            # TGL column always stays its own separate cell, even on a
            # blocked (holiday/leave) row.
            self.table.setItem(row, DATE_COLUMN_INDEX, self._read_only_item(str(record.day), cell_color))

            blocked_label = record.holiday_name or record.leave_type
            if blocked_label:
                self._fill_blocked_row(row, blocked_label)
            else:
                for column_index, field_name in CATEGORY_COLUMNS.items():
                    value = getattr(record, field_name)
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setForeground(NORMAL_TEXT_COLOR)
                    item.setBackground(cell_color)
                    self.table.setItem(row, column_index, item)

        self._render_total_row()
        self.table.blockSignals(False)

    def _render_total_row(self) -> None:
        # Mirrors DocumentGenerator's TOTAL row so the user sees, live,
        # exactly what will end up in the generated Word document.
        total_row = len(self._records)
        totals = self.summary_calculator.calculate(self._records)

        label_item = self._read_only_item("TOTAL", TOTAL_BACKGROUND_COLOR)
        self._make_bold(label_item)
        self.table.setItem(total_row, DATE_COLUMN_INDEX, label_item)

        for column_index, field_name in CATEGORY_COLUMNS.items():
            item = self._read_only_item(str(totals[field_name]), TOTAL_BACKGROUND_COLOR)
            item.setTextAlignment(Qt.AlignCenter)
            self._make_bold(item)
            self.table.setItem(total_row, column_index, item)

    def _make_bold(self, item: QTableWidgetItem) -> None:
        font = item.font()
        font.setBold(True)
        item.setFont(font)

    def _fill_blocked_row(self, row: int, label: str) -> None:
        item = self._read_only_item(label.upper(), BLOCKED_BACKGROUND_COLOR)
        item.setForeground(BLOCKED_TEXT_COLOR)
        item.setTextAlignment(Qt.AlignCenter)

        self.table.setItem(row, FIRST_CATEGORY_COLUMN, item)
        self.table.setSpan(row, FIRST_CATEGORY_COLUMN, 1, CATEGORY_COLUMN_COUNT)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        row = item.row()

        # The TOTAL row itself is read-only, so this only ever fires for
        # real data rows.
        if row >= len(self._records):
            return

        record = self._records[row]
        column = item.column()

        if column in CATEGORY_COLUMNS:
            value = self._parse_count(item.text())
            if value is None:
                # Revert the cell to the last valid value instead of letting
                # garbage silently become 0 (which would corrupt the report).
                self.table.blockSignals(True)
                item.setText(str(getattr(record, CATEGORY_COLUMNS[column])))
                self.table.blockSignals(False)
                QMessageBox.warning(
                    self,
                    "Input Tidak Valid",
                    "Jumlah kegiatan harus berupa angka bulat (contoh: 0, 3, 10).",
                )
                return

            setattr(record, CATEGORY_COLUMNS[column], value)
            self.table.blockSignals(True)
            self._render_total_row()
            self.table.blockSignals(False)

    def _parse_count(self, text: str) -> int | None:
        stripped = text.strip()
        if stripped == "":
            return 0
        if not stripped.isdigit():
            return None
        return int(stripped)

    def get_records(self) -> list[ActivityRecord]:
        return self._records

    def _read_only_item(self, text: str, background: QColor) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        item.setForeground(NORMAL_TEXT_COLOR)
        item.setBackground(background)
        return item
