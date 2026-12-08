import logging

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QMessageBox,
    QStyle,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.activity_record import ActivityRecord
from services.activity_draft_repository import ActivityDraftRepository
from services.summary_calculator import SummaryCalculator
from services.template_registry import BUILTIN_TEMPLATE, CATEGORY_CATALOG, TemplateDefinition
from ui.widgets.page_header import PageHeader

log = logging.getLogger(__name__)

DATE_COLUMN_INDEX = 0

FIRST_CATEGORY_COLUMN = 1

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
SELECTED_BACKGROUND_COLOR = QColor("#FFFFFF")
SELECTED_BORDER_COLOR = QColor("#000000")
SELECTED_TEXT_COLOR = QColor("#000000")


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

    def paint(self, painter, option, index) -> None:
        # The QSS ::item:selected styling is overridden by the explicit
        # per-cell backgrounds set in load_records, so the selected cell is
        # painted here: a white fill + black border marks the active cell on
        # every row type (white, gray, soft-blue weekend, navy blocked).
        if option.state & QStyle.State_Selected:
            painter.save()
            painter.fillRect(option.rect.adjusted(1, 1, -1, -1), SELECTED_BACKGROUND_COLOR)
            painter.setPen(QPen(SELECTED_BORDER_COLOR, 2))
            painter.drawRect(option.rect.adjusted(1, 1, -1, -1))
            painter.setPen(SELECTED_TEXT_COLOR)
            painter.drawText(option.rect, Qt.AlignCenter, index.data(Qt.DisplayRole) or "")
            painter.restore()
        else:
            super().paint(painter, option, index)


class ActivityPage(QWidget):
    def __init__(
        self,
        draft_repository: ActivityDraftRepository | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.draft_repository = draft_repository

        layout = QVBoxLayout(self)

        title = PageHeader(
            "Aktivitas Bulanan",
            "Isi jumlah kegiatan harian. Gunakan tombol panah untuk berpindah sel; perubahan tersimpan otomatis.",
        )
        layout.addWidget(title)

        self.table = QTableWidget()
        self.table.setObjectName("activityTable")
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(
            QAbstractItemView.DoubleClicked
            | QAbstractItemView.EditKeyPressed
            | QAbstractItemView.AnyKeyPressed
        )
        self.table.setWordWrap(True)

        header = self.table.horizontalHeader()
        # Stretch every column to the available width. Using ResizeToContents
        # made columns jump around while the user typed (e.g. "1" -> "10"),
        # which is confusing for older users. The date column stays fixed.
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(DATE_COLUMN_INDEX, QHeaderView.Fixed)
        header.resizeSection(DATE_COLUMN_INDEX, 64)
        header.setMinimumSectionSize(56)
        header.setStretchLastSection(False)
        header.setFixedHeight(42)

        self.table.itemChanged.connect(self._on_item_changed)
        self.table.setItemDelegate(ArrowKeyNavigationDelegate(self.table))
        layout.addWidget(self.table)

        self._records: list[ActivityRecord] = []
        self._template: TemplateDefinition = BUILTIN_TEMPLATE
        self.summary_calculator = SummaryCalculator()

    def load_records(self, records: list[ActivityRecord], template: TemplateDefinition | None = None) -> None:
        if template is not None:
            self._template = template

        self._records = records
        self._apply_saved_counts()

        categories = self._template.categories
        self._configure_columns(categories)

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
                for column_index, column in enumerate(categories, start=FIRST_CATEGORY_COLUMN):
                    value = record.counts.get(column.key, 0)
                    item = QTableWidgetItem(str(value))
                    item.setTextAlignment(Qt.AlignCenter)
                    item.setForeground(NORMAL_TEXT_COLOR)
                    item.setBackground(cell_color)
                    self.table.setItem(row, column_index, item)

        self._render_total_row()
        self.table.blockSignals(False)

    def _apply_saved_counts(self) -> None:
        """Overlay auto-saved draft values for the loaded period/template."""
        if self.draft_repository is None or not self._records:
            return

        start_date = self._records[0].date
        end_date = self._records[-1].date
        saved = self.draft_repository.get_counts(start_date, end_date, self._template.id)
        if not saved:
            return

        category_keys = set(self._template.category_keys())
        for record in self._records:
            for key in category_keys:
                value = saved.get((record.date, key))
                if value is not None:
                    record.counts[key] = value

    def _save_count(self, record: ActivityRecord, category_key: str, value: int) -> None:
        if self.draft_repository is None:
            return
        try:
            self.draft_repository.set_count(record.date, self._template.id, category_key, value)
        except Exception:  # noqa: BLE001 - a failed autosave must not break editing
            log.warning("Gagal menyimpan draf aktivitas %s/%s", record.date, category_key, exc_info=True)

    def _configure_columns(self, categories) -> None:
        def _label(column) -> str:
            if column.label:
                return column.label
            info = CATEGORY_CATALOG.get(column.key)
            return info.label if info else (column.key or "Kolom")

        headers = ["TGL"] + [_label(column) for column in categories]
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        for column_index, column in enumerate(categories, start=FIRST_CATEGORY_COLUMN):
            info = CATEGORY_CATALOG.get(column.key)
            tooltip = info.tooltip if info else (column.key or "Kolom")
            self.table.horizontalHeaderItem(column_index).setToolTip(tooltip)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(DATE_COLUMN_INDEX, QHeaderView.Fixed)
        header.resizeSection(DATE_COLUMN_INDEX, 64)
        header.setStretchLastSection(False)

    def _render_total_row(self) -> None:
        # Mirrors DocumentGenerator's TOTAL row so the user sees, live,
        # exactly what will end up in the generated Word document.
        total_row = len(self._records)
        totals = self.summary_calculator.calculate(self._records, self._template.category_keys())

        label_item = self._read_only_item("TOTAL", TOTAL_BACKGROUND_COLOR)
        self._make_bold(label_item)
        self.table.setItem(total_row, DATE_COLUMN_INDEX, label_item)

        for column_index, column in enumerate(self._template.categories, start=FIRST_CATEGORY_COLUMN):
            item = self._read_only_item(str(totals[column.key]), TOTAL_BACKGROUND_COLOR)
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
        self.table.setSpan(row, FIRST_CATEGORY_COLUMN, 1, len(self._template.categories))

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        row = item.row()

        # The TOTAL row itself is read-only, so this only ever fires for
        # real data rows.
        if row >= len(self._records):
            return

        record = self._records[row]
        column = item.column()

        category_index = column - FIRST_CATEGORY_COLUMN
        if 0 <= category_index < len(self._template.categories):
            key = self._template.categories[category_index].key
            value = self._parse_count(item.text())
            if value is None:
                # Revert the cell to the last valid value instead of letting
                # garbage silently become 0 (which would corrupt the report).
                self.table.blockSignals(True)
                item.setText(str(record.counts.get(key, 0)))
                self.table.blockSignals(False)
                QMessageBox.warning(
                    self,
                    "Input Tidak Valid",
                    "Jumlah kegiatan harus berupa angka bulat (contoh: 0, 3, 10).",
                )
                return

            record.counts[key] = value
            self._save_count(record, key, value)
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
