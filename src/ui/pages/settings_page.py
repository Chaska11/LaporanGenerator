from datetime import date as date_type
from datetime import timedelta

from PySide6.QtCore import Qt, QDate, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDateEdit,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from database.db import transaction
from models.employee import Employee
from models.holiday import Holiday
from models.leave import Leave
from models.signer import Signer
from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from ui.multi_date_dialog import MultiDateDialog
from ui.widgets.auto_height_table import AutoHeightTable
from ui.widgets.page_header import PageHeader

DATE_COLUMN_INDEX = 0
LABEL_COLUMN_INDEX = 1

EMPLOYEE_COLUMNS = ("Nama", "NIP", "Pangkat", "Golongan", "Jabatan")
SIGNER_COLUMNS = ("Nama", "Jabatan", "Pangkat", "NIP")


class SettingsPage(QWidget):
    settings_saved = Signal()

    def __init__(
        self,
        employee_repository: EmployeeRepository,
        signer_repository: SignerRepository,
        holiday_repository: HolidayRepository,
        leave_repository: LeaveRepository,
        app_settings_repository: AppSettingsRepository,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.employee_repository = employee_repository
        self.signer_repository = signer_repository
        self.holiday_repository = holiday_repository
        self.leave_repository = leave_repository
        self.app_settings_repository = app_settings_repository
        self._dirty = False

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        outer_layout.addWidget(scroll_area)

        content = QWidget()
        layout = QVBoxLayout(content)

        layout.addWidget(PageHeader("Settings", "Kelola data master: pegawai, penandatangan, hari libur, cuti, dan folder output."))

        layout.addWidget(self._create_employee_master_group())
        layout.addWidget(self._create_signer_master_group())
        layout.addWidget(self._create_holiday_group())
        layout.addWidget(self._create_leave_group())
        layout.addWidget(self._create_default_output_group())

        layout.addStretch()

        layout.addLayout(self._create_buttons())

        scroll_area.setWidget(content)

        self._connect_signals()
        self._load_data()
        self._update_unsaved_label()

    def _create_employee_master_group(self) -> QGroupBox:
        group_box = QGroupBox("Master Pegawai")

        layout = QVBoxLayout(group_box)

        self.employee_name_edit = QLineEdit()
        self.employee_name_edit.setPlaceholderText("Nama")
        self.employee_nip_edit = QLineEdit()
        self.employee_nip_edit.setPlaceholderText("NIP")
        self.employee_rank_edit = QLineEdit()
        self.employee_rank_edit.setPlaceholderText("Pangkat")
        self.employee_group_edit = QLineEdit()
        self.employee_group_edit.setPlaceholderText("Golongan")
        self.employee_position_edit = QLineEdit()
        self.employee_position_edit.setPlaceholderText("Jabatan")

        self.add_employee_button = QPushButton("Tambah")
        self.remove_employee_button = QPushButton("Hapus Terpilih")

        input_row = QHBoxLayout()
        for field in (
            self.employee_name_edit,
            self.employee_nip_edit,
            self.employee_rank_edit,
            self.employee_group_edit,
            self.employee_position_edit,
        ):
            input_row.addWidget(field)
        input_row.addWidget(self.add_employee_button)
        layout.addLayout(input_row)

        self.employee_table = AutoHeightTable()
        self.employee_table.setColumnCount(len(EMPLOYEE_COLUMNS))
        self.employee_table.setHorizontalHeaderLabels(EMPLOYEE_COLUMNS)
        self._style_table(self.employee_table, stretch_all=True)
        self._enable_master_editing(self.employee_table)
        layout.addWidget(self.employee_table)

        remove_employee_row = QHBoxLayout()
        remove_employee_row.addStretch()
        remove_employee_row.addWidget(self.remove_employee_button)
        layout.addLayout(remove_employee_row)

        return group_box

    def _create_signer_master_group(self) -> QGroupBox:
        group_box = QGroupBox("Master Penandatangan")

        layout = QVBoxLayout(group_box)

        self.signer_name_edit = QLineEdit()
        self.signer_name_edit.setPlaceholderText("Nama")
        self.signer_position_edit = QLineEdit()
        self.signer_position_edit.setPlaceholderText("Jabatan")
        self.signer_rank_edit = QLineEdit()
        self.signer_rank_edit.setPlaceholderText("Pangkat")
        self.signer_nip_edit = QLineEdit()
        self.signer_nip_edit.setPlaceholderText("NIP")

        self.add_signer_button = QPushButton("Tambah")
        self.remove_signer_button = QPushButton("Hapus Terpilih")

        input_row = QHBoxLayout()
        for field in (
            self.signer_name_edit,
            self.signer_position_edit,
            self.signer_rank_edit,
            self.signer_nip_edit,
        ):
            input_row.addWidget(field)
        input_row.addWidget(self.add_signer_button)
        layout.addLayout(input_row)

        self.signer_table = AutoHeightTable()
        self.signer_table.setColumnCount(len(SIGNER_COLUMNS))
        self.signer_table.setHorizontalHeaderLabels(SIGNER_COLUMNS)
        self._style_table(self.signer_table, stretch_all=True)
        self._enable_master_editing(self.signer_table)
        layout.addWidget(self.signer_table)

        remove_signer_row = QHBoxLayout()
        remove_signer_row.addStretch()
        remove_signer_row.addWidget(self.remove_signer_button)
        layout.addLayout(remove_signer_row)

        return group_box

    def _add_master_row(self, table: QTableWidget, values: tuple[str, ...]) -> None:
        row = table.rowCount()
        table.insertRow(row)

        for column, value in enumerate(values):
            # Keep the item editable so a mistyped value can be corrected
            # in place (double-click the cell).
            item = QTableWidgetItem(value)
            item.setToolTip(value)
            table.setItem(row, column, item)

    def _create_holiday_group(self) -> QGroupBox:
        group_box = QGroupBox("Hari Libur")

        layout = QVBoxLayout(group_box)

        self.holiday_start_date_edit = QDateEdit()
        self.holiday_start_date_edit.setCalendarPopup(True)
        self.holiday_start_date_edit.setDate(QDate.currentDate())

        self.holiday_end_date_edit = QDateEdit()
        self.holiday_end_date_edit.setCalendarPopup(True)
        self.holiday_end_date_edit.setDate(QDate.currentDate())

        self.holiday_name_edit = QLineEdit()
        self.holiday_name_edit.setPlaceholderText("Contoh: Libur Nasional")

        self.add_holiday_button = QPushButton("Tambah")
        self.pick_holiday_dates_button = QPushButton("Pilih Tanggal")
        self.remove_holiday_button = QPushButton("Hapus Terpilih")
        self.reset_holidays_button = QPushButton("Reset")

        input_row = QHBoxLayout()
        input_row.addWidget(QLabel("Dari"))
        input_row.addWidget(self.holiday_start_date_edit)
        input_row.addWidget(QLabel("Sampai"))
        input_row.addWidget(self.holiday_end_date_edit)
        input_row.addWidget(self.holiday_name_edit)
        input_row.addWidget(self.add_holiday_button)
        input_row.addWidget(self.pick_holiday_dates_button)
        layout.addLayout(input_row)

        self.holiday_table = self._create_entry_table()
        layout.addWidget(self.holiday_table)

        holiday_buttons_row = QHBoxLayout()
        holiday_buttons_row.addWidget(self.remove_holiday_button)
        holiday_buttons_row.addStretch()
        holiday_buttons_row.addWidget(self.reset_holidays_button)
        layout.addLayout(holiday_buttons_row)

        return group_box

    def _create_leave_group(self) -> QGroupBox:
        group_box = QGroupBox("Cuti")

        layout = QVBoxLayout(group_box)

        self.leave_start_date_edit = QDateEdit()
        self.leave_start_date_edit.setCalendarPopup(True)
        self.leave_start_date_edit.setDate(QDate.currentDate())

        self.leave_end_date_edit = QDateEdit()
        self.leave_end_date_edit.setCalendarPopup(True)
        self.leave_end_date_edit.setDate(QDate.currentDate())

        self.leave_type_edit = QLineEdit()
        self.leave_type_edit.setPlaceholderText("Contoh: Cuti, Sakit, Dinas Luar")

        self.add_leave_button = QPushButton("Tambah")
        self.pick_leave_dates_button = QPushButton("Pilih Tanggal")
        self.remove_leave_button = QPushButton("Hapus Terpilih")
        self.reset_leaves_button = QPushButton("Reset")

        input_row = QHBoxLayout()
        input_row.addWidget(QLabel("Dari"))
        input_row.addWidget(self.leave_start_date_edit)
        input_row.addWidget(QLabel("Sampai"))
        input_row.addWidget(self.leave_end_date_edit)
        input_row.addWidget(self.leave_type_edit)
        input_row.addWidget(self.add_leave_button)
        input_row.addWidget(self.pick_leave_dates_button)
        layout.addLayout(input_row)

        self.leave_table = self._create_entry_table()
        layout.addWidget(self.leave_table)

        leave_buttons_row = QHBoxLayout()
        leave_buttons_row.addWidget(self.remove_leave_button)
        leave_buttons_row.addStretch()
        leave_buttons_row.addWidget(self.reset_leaves_button)
        layout.addLayout(leave_buttons_row)

        return group_box

    def _style_table(self, table: QTableWidget, stretch_all: bool = False) -> None:
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.verticalHeader().setDefaultSectionSize(34)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        if stretch_all:
            table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

    def _enable_master_editing(self, table: QTableWidget) -> None:
        """Let the user fix a mistyped name/jabatan/NIP directly in the row
        (double-click a cell to edit). Values are read back on save, so no
        separate dialog is needed."""
        table.setEditTriggers(
            QAbstractItemView.DoubleClicked
            | QAbstractItemView.EditKeyPressed
            | QAbstractItemView.AnyKeyPressed
        )

    def _create_entry_table(self) -> AutoHeightTable:
        table = AutoHeightTable()
        table.setColumnCount(2)
        table.setHorizontalHeaderLabels(("Tanggal", "Keterangan"))
        self._style_table(table)
        table.horizontalHeader().setSectionResizeMode(DATE_COLUMN_INDEX, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(LABEL_COLUMN_INDEX, QHeaderView.Stretch)
        return table

    def _create_default_output_group(self) -> QGroupBox:
        group_box = QGroupBox("Lokasi Default Output")

        form_layout = QFormLayout(group_box)

        self.default_folder_edit = QLineEdit()
        self.default_folder_edit.setReadOnly(True)
        self.default_folder_edit.setPlaceholderText("Belum dipilih")

        self.select_default_folder_button = QPushButton("Pilih Folder")

        folder_widget = QWidget()
        folder_layout = QHBoxLayout(folder_widget)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        folder_layout.addWidget(self.default_folder_edit)
        folder_layout.addWidget(self.select_default_folder_button)

        form_layout.addRow(QLabel("Folder Default"), folder_widget)

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.unsaved_label = QLabel("Perubahan belum disimpan")
        self.unsaved_label.setProperty("role", "hint")
        self.unsaved_label.setVisible(False)

        self.save_settings_button = QPushButton("Simpan Pengaturan")
        self.save_settings_button.setObjectName("primary")

        buttons_layout.addWidget(self.unsaved_label)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.save_settings_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.select_default_folder_button.clicked.connect(self._select_default_output_folder)
        self.add_employee_button.clicked.connect(self._add_employee)
        self.remove_employee_button.clicked.connect(lambda: self._remove_selected_row(self.employee_table))
        self.add_signer_button.clicked.connect(self._add_signer)
        self.remove_signer_button.clicked.connect(lambda: self._remove_selected_row(self.signer_table))
        self.employee_table.itemChanged.connect(self._on_master_item_changed)
        self.signer_table.itemChanged.connect(self._on_master_item_changed)
        self.add_holiday_button.clicked.connect(self._add_holiday)
        self.pick_holiday_dates_button.clicked.connect(self._pick_holiday_dates)
        self.remove_holiday_button.clicked.connect(lambda: self._remove_selected_row(self.holiday_table))
        self.reset_holidays_button.clicked.connect(self._reset_holidays)
        self.add_leave_button.clicked.connect(self._add_leave)
        self.pick_leave_dates_button.clicked.connect(self._pick_leave_dates)
        self.remove_leave_button.clicked.connect(lambda: self._remove_selected_row(self.leave_table))
        self.reset_leaves_button.clicked.connect(self._reset_leaves)
        self.save_settings_button.clicked.connect(self._on_save_settings)

    def _load_data(self) -> None:
        self._loading_master_data = True
        for employee in self.employee_repository.get_all():
            self._add_master_row(
                self.employee_table,
                (employee.name, employee.nip, employee.rank, employee.group, employee.position),
            )

        for signer in self.signer_repository.get_all():
            self._add_master_row(
                self.signer_table,
                (signer.name, signer.position, signer.rank, signer.nip),
            )

        for holiday in self.holiday_repository.get_all():
            self._add_entry_row(self.holiday_table, holiday.date, holiday.name)

        for leave in self.leave_repository.get_all():
            self._add_entry_row(self.leave_table, leave.date, leave.leave_type)

        default_folder = self.app_settings_repository.get_default_output_folder()
        if default_folder:
            self.default_folder_edit.setText(default_folder)
            self.default_folder_edit.setCursorPosition(0)
        self._loading_master_data = False

    def _on_master_item_changed(self, item) -> None:
        # itemChanged also fires while the master rows are being (re)populated;
        # ignore those so opening Settings doesn't mark the page dirty.
        if getattr(self, "_loading_master_data", False):
            return
        self._mark_dirty()

    def _on_save_settings(self) -> bool:
        try:
            with transaction() as session:
                self.employee_repository.replace_all(self.get_employees(), session)
                self.signer_repository.replace_all(self.get_signers(), session)
                self.holiday_repository.replace_all(self.get_holidays(), session)
                self.leave_repository.replace_all(self.get_leaves(), session)
                self.app_settings_repository.set_default_output_folder(self.default_folder_edit.text(), session)
        except Exception as error:
            QMessageBox.critical(self, "Gagal Menyimpan", f"Pengaturan tidak dapat disimpan.\n\n{error}")
            return False

        self._dirty = False
        self._update_unsaved_label()
        self.settings_saved.emit()
        QMessageBox.information(self, "Tersimpan", "Pengaturan berhasil disimpan.")
        return True

    def _mark_dirty(self) -> None:
        self._dirty = True
        self._update_unsaved_label()

    def _update_unsaved_label(self) -> None:
        self.unsaved_label.setVisible(self._dirty)

    def is_dirty(self) -> bool:
        return self._dirty

    def confirm_unsaved(self, parent: QWidget) -> bool:
        """Prompt when leaving with unsaved changes. Returns True to proceed."""
        if not self._dirty:
            return True

        answer = QMessageBox.question(
            parent,
            "Perubahan Belum Disimpan",
            "Ada perubahan yang belum disimpan di halaman Settings.\n"
            "Simpan sekarang?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )

        if answer == QMessageBox.Save:
            # Only proceed when the save actually persisted (e.g. a duplicate
            # date violating the unique constraint keeps the window open).
            return self._on_save_settings()
        if answer == QMessageBox.Discard:
            return True
        return False

    def _select_default_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Pilih Folder")

        if folder:
            self.default_folder_edit.setText(folder)
            self.default_folder_edit.setCursorPosition(0)
            self._mark_dirty()

    def _add_employee(self) -> None:
        name = self.employee_name_edit.text()

        if not name:
            return

        self._add_master_row(
            self.employee_table,
            (
                name,
                self.employee_nip_edit.text(),
                self.employee_rank_edit.text(),
                self.employee_group_edit.text(),
                self.employee_position_edit.text(),
            ),
        )

        for field in (
            self.employee_name_edit,
            self.employee_nip_edit,
            self.employee_rank_edit,
            self.employee_group_edit,
            self.employee_position_edit,
        ):
            field.clear()

        self._mark_dirty()

    def _add_signer(self) -> None:
        name = self.signer_name_edit.text()

        if not name:
            return

        self._add_master_row(
            self.signer_table,
            (
                name,
                self.signer_position_edit.text(),
                self.signer_rank_edit.text(),
                self.signer_nip_edit.text(),
            ),
        )

        for field in (
            self.signer_name_edit,
            self.signer_position_edit,
            self.signer_rank_edit,
            self.signer_nip_edit,
        ):
            field.clear()

        self._mark_dirty()

    def _add_holiday(self) -> None:
        name = self.holiday_name_edit.text()

        if not name:
            return

        self._add_entry_range(
            self.holiday_table,
            self.holiday_start_date_edit.date().toPython(),
            self.holiday_end_date_edit.date().toPython(),
            name,
        )
        self.holiday_name_edit.clear()
        self._mark_dirty()

    def _add_leave(self) -> None:
        leave_type = self.leave_type_edit.text()

        if not leave_type:
            return

        self._add_entry_range(
            self.leave_table,
            self.leave_start_date_edit.date().toPython(),
            self.leave_end_date_edit.date().toPython(),
            leave_type,
        )
        self.leave_type_edit.clear()
        self._mark_dirty()

    def _reset_holidays(self) -> None:
        self._reset_entries(self.holiday_table, "Hari Libur")

    def _reset_leaves(self) -> None:
        self._reset_entries(self.leave_table, "Cuti")

    def _reset_entries(self, table: QTableWidget, section_name: str) -> None:
        if table.rowCount() == 0:
            return

        answer = QMessageBox.question(
            self,
            "Reset",
            f"Hapus semua data {section_name}? Perubahan hanya berlaku setelah ditekan Simpan Pengaturan.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            table.setRowCount(0)
            self._mark_dirty()

    def _add_entry_range(
        self,
        table: QTableWidget,
        start_date: date_type,
        end_date: date_type,
        label: str,
    ) -> None:
        # Adds one row per date in [start_date, end_date] with the same
        # label, so a multi-day holiday/leave can be entered in one go
        # instead of adding each date separately.
        if end_date < start_date:
            start_date, end_date = end_date, start_date

        current_date = start_date
        while current_date <= end_date:
            self._add_entry_row(table, current_date, label)
            current_date += timedelta(days=1)

    def _pick_holiday_dates(self) -> None:
        name = self.holiday_name_edit.text()

        if not name:
            return

        reference_date = self.holiday_start_date_edit.date().toPython()
        dialog = MultiDateDialog(reference_date.year, reference_date.month, self)

        if dialog.exec() == QDialog.Accepted:
            for entry_date in dialog.selected_dates():
                self._add_entry_row(self.holiday_table, entry_date, name)
            self.holiday_name_edit.clear()
            self._mark_dirty()

    def _pick_leave_dates(self) -> None:
        leave_type = self.leave_type_edit.text()

        if not leave_type:
            return

        reference_date = self.leave_start_date_edit.date().toPython()
        dialog = MultiDateDialog(reference_date.year, reference_date.month, self)

        if dialog.exec() == QDialog.Accepted:
            for entry_date in dialog.selected_dates():
                self._add_entry_row(self.leave_table, entry_date, leave_type)
            self.leave_type_edit.clear()
            self._mark_dirty()

    def _add_entry_row(self, table: QTableWidget, entry_date: date_type, label: str) -> None:
        # Skip dates already present so a date can never be entered twice
        # (mirrors the UNIQUE constraint on the Holiday/Leave tables).
        for row in range(table.rowCount()):
            if table.item(row, DATE_COLUMN_INDEX).data(Qt.UserRole) == entry_date:
                return

        row = table.rowCount()
        table.insertRow(row)

        date_item = QTableWidgetItem(entry_date.strftime("%d-%m-%Y"))
        date_item.setData(Qt.UserRole, entry_date)
        date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable)

        label_item = QTableWidgetItem(label)
        label_item.setFlags(label_item.flags() & ~Qt.ItemIsEditable)
        label_item.setToolTip(label)

        table.setItem(row, DATE_COLUMN_INDEX, date_item)
        table.setItem(row, LABEL_COLUMN_INDEX, label_item)

    def _remove_selected_row(self, table: QTableWidget) -> None:
        row = table.currentRow()

        if row >= 0:
            table.removeRow(row)
            self._mark_dirty()

    def get_employees(self) -> list[Employee]:
        return [
            Employee(
                name=self.employee_table.item(row, 0).text(),
                nip=self.employee_table.item(row, 1).text(),
                rank=self.employee_table.item(row, 2).text(),
                group=self.employee_table.item(row, 3).text(),
                position=self.employee_table.item(row, 4).text(),
            )
            for row in range(self.employee_table.rowCount())
        ]

    def get_signers(self) -> list[Signer]:
        return [
            Signer(
                name=self.signer_table.item(row, 0).text(),
                position=self.signer_table.item(row, 1).text(),
                rank=self.signer_table.item(row, 2).text(),
                nip=self.signer_table.item(row, 3).text(),
            )
            for row in range(self.signer_table.rowCount())
        ]

    def get_holidays(self) -> list[Holiday]:
        return [
            Holiday(
                date=self.holiday_table.item(row, DATE_COLUMN_INDEX).data(Qt.UserRole),
                name=self.holiday_table.item(row, LABEL_COLUMN_INDEX).text(),
            )
            for row in range(self.holiday_table.rowCount())
        ]

    def get_leaves(self) -> list[Leave]:
        return [
            Leave(
                date=self.leave_table.item(row, DATE_COLUMN_INDEX).data(Qt.UserRole),
                leave_type=self.leave_table.item(row, LABEL_COLUMN_INDEX).text(),
            )
            for row in range(self.leave_table.rowCount())
        ]
