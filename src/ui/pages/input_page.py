import calendar
import datetime

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from models.holiday import Holiday
from models.input_data import InputData
from models.leave import Leave
from services.activity_planner import ActivityPlanner
from services.app_settings_repository import AppSettingsRepository
from services.document_generator import DocumentGenerator
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from services.template_registry import TemplateRegistry
from ui.multi_date_dialog import MultiDateDialog
from ui.widgets.auto_height_table import AutoHeightTable
from ui.widgets.page_header import PageHeader
from utils.constants import MONTHS
from utils.report_state import ReportState

DATE_COLUMN_INDEX = 0
LABEL_COLUMN_INDEX = 1


class InputPage(QWidget):
    activity_generated = Signal(list, object)
    show_preview_requested = Signal()
    message_requested = Signal(str)
    template_changed = Signal(str)

    def __init__(
        self,
        employee_repository: EmployeeRepository,
        signer_repository: SignerRepository,
        holiday_repository: HolidayRepository,
        leave_repository: LeaveRepository,
        app_settings_repository: AppSettingsRepository,
        report_state: ReportState,
        document_generator: DocumentGenerator,
        activity_planner: ActivityPlanner,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.employee_repository = employee_repository
        self.signer_repository = signer_repository
        self.holiday_repository = holiday_repository
        self.leave_repository = leave_repository
        self.app_settings_repository = app_settings_repository
        self.report_state = report_state
        self.document_generator = document_generator
        self.activity_planner = activity_planner
        self.template_registry = TemplateRegistry(app_settings_repository)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        outer_layout.addWidget(scroll_area, 1)

        content = QWidget()
        layout = QVBoxLayout(content)

        layout.addWidget(
            PageHeader("Input Laporan", "Pilih periode laporan, atur hari libur/cuti, dan pilih data laporan.")
        )

        layout.addWidget(self._create_period_group())
        layout.addWidget(self._create_holiday_group())
        layout.addWidget(self._create_leave_group())
        layout.addWidget(self._create_template_group())
        layout.addWidget(self._create_document_info_group())
        layout.addWidget(self._create_signer_group())
        layout.addWidget(self._create_employee_group())

        layout.addStretch()

        scroll_area.setWidget(content)

        # Action buttons live in a fixed footer so they remain reachable while
        # the long form above is scrolled.
        self.action_bar = QFrame()
        self.action_bar.setObjectName("inputActionBar")
        action_layout = QHBoxLayout(self.action_bar)
        action_layout.setContentsMargins(16, 10, 16, 10)
        action_layout.addLayout(self._create_buttons())
        outer_layout.addWidget(self.action_bar)

        self._connect_signals()
        self._on_period_changed()
        self.refresh_master_data()

    def _create_period_group(self) -> QGroupBox:
        group_box = QGroupBox("Periode")

        form_layout = QFormLayout(group_box)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form_layout.setFormAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.month_combo = QComboBox()
        self.month_combo.addItems(MONTHS)
        self.month_combo.setCurrentIndex(datetime.date.today().month - 1)
        self.month_combo.setMinimumWidth(180)

        self.year_spinbox = QSpinBox()
        self.year_spinbox.setMinimum(2000)
        self.year_spinbox.setMaximum(2100)
        self.year_spinbox.setValue(datetime.date.today().year)
        self.year_spinbox.setMinimumWidth(180)

        self.quarter_edit = QLineEdit()
        self.quarter_edit.setReadOnly(True)
        self.quarter_edit.setMinimumWidth(180)

        form_layout.addRow(QLabel("Bulan"), self.month_combo)
        form_layout.addRow(QLabel("Tahun"), self.year_spinbox)
        form_layout.addRow(QLabel("Triwulan"), self.quarter_edit)

        return group_box

    def _create_holiday_group(self) -> QGroupBox:
        group_box = QGroupBox("Hari Libur")

        layout = QVBoxLayout(group_box)

        self.holiday_start_date_edit = QDateEdit()
        self.holiday_start_date_edit.setCalendarPopup(True)

        self.holiday_end_date_edit = QDateEdit()
        self.holiday_end_date_edit.setCalendarPopup(True)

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
        layout.addLayout(input_row)

        self.holiday_table = self._create_entry_table()
        layout.addWidget(self.holiday_table)

        holiday_buttons_row = QHBoxLayout()
        holiday_buttons_row.addWidget(self.pick_holiday_dates_button)
        holiday_buttons_row.addStretch()
        holiday_buttons_row.addWidget(self.remove_holiday_button)
        holiday_buttons_row.addWidget(self.reset_holidays_button)
        layout.addLayout(holiday_buttons_row)

        return group_box

    def _create_leave_group(self) -> QGroupBox:
        group_box = QGroupBox("Cuti")

        layout = QVBoxLayout(group_box)

        self.leave_start_date_edit = QDateEdit()
        self.leave_start_date_edit.setCalendarPopup(True)

        self.leave_end_date_edit = QDateEdit()
        self.leave_end_date_edit.setCalendarPopup(True)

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
        layout.addLayout(input_row)

        self.leave_table = self._create_entry_table()
        layout.addWidget(self.leave_table)

        leave_buttons_row = QHBoxLayout()
        leave_buttons_row.addWidget(self.pick_leave_dates_button)
        leave_buttons_row.addStretch()
        leave_buttons_row.addWidget(self.remove_leave_button)
        leave_buttons_row.addWidget(self.reset_leaves_button)
        layout.addLayout(leave_buttons_row)

        return group_box

    def _create_template_group(self) -> QGroupBox:
        group_box = QGroupBox("Template Laporan")

        form_layout = QFormLayout(group_box)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form_layout.setFormAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.template_combo = QComboBox()
        self.template_combo.setToolTip("Format tabel kegiatan dan kop surat yang dipakai laporan")
        self.template_combo.setMinimumWidth(350)

        form_layout.addRow(QLabel("Template"), self.template_combo)

        return group_box

    def _create_document_info_group(self) -> QGroupBox:
        group_box = QGroupBox("Informasi Dokumen")

        form_layout = QFormLayout(group_box)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form_layout.setFormAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.document_number_edit = QLineEdit()
        self.document_number_edit.setReadOnly(True)
        self.document_number_edit.setPlaceholderText("Akan diisi setelah upload ke SRIKANDI")
        self.document_number_edit.setMinimumWidth(350)

        self.signing_date_edit = QLineEdit()
        self.signing_date_edit.setPlaceholderText("Contoh: 31 Juli 2026")
        self.signing_date_edit.setToolTip("Tanggal penandatanganan surat keterangan")
        self.signing_date_edit.setMinimumWidth(350)

        form_layout.addRow(QLabel("Nomor Surat"), self.document_number_edit)
        form_layout.addRow(QLabel("Tanggal TTD"), self.signing_date_edit)

        return group_box

    def _create_signer_group(self) -> QGroupBox:
        group_box = QGroupBox("Penandatangan")

        form_layout = QFormLayout(group_box)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form_layout.setFormAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.signer_combo = QComboBox()
        self.signer_combo.setToolTip("Pejabat yang menandatangani surat keterangan")
        self.signer_combo.setMinimumWidth(350)

        self.signer_position_edit = QLineEdit()
        self.signer_position_edit.setReadOnly(True)
        self.signer_position_edit.setMinimumWidth(350)

        self.signer_rank_edit = QLineEdit()
        self.signer_rank_edit.setReadOnly(True)
        self.signer_rank_edit.setMinimumWidth(350)

        self.signer_nip_edit = QLineEdit()
        self.signer_nip_edit.setReadOnly(True)
        self.signer_nip_edit.setMinimumWidth(350)

        form_layout.addRow(QLabel("Nama"), self.signer_combo)
        form_layout.addRow(QLabel("Jabatan"), self.signer_position_edit)
        form_layout.addRow(QLabel("Pangkat"), self.signer_rank_edit)
        form_layout.addRow(QLabel("NIP"), self.signer_nip_edit)

        return group_box

    def _create_employee_group(self) -> QGroupBox:
        group_box = QGroupBox("Pegawai yang Direkap")

        form_layout = QFormLayout(group_box)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form_layout.setFormAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.employee_combo = QComboBox()
        self.employee_combo.setToolTip("Pegawai yang aktivitasnya direkap dalam laporan")
        self.employee_combo.setMinimumWidth(350)

        self.employee_nip_edit = QLineEdit()
        self.employee_nip_edit.setReadOnly(True)
        self.employee_nip_edit.setMinimumWidth(350)

        self.employee_rank_edit = QLineEdit()
        self.employee_rank_edit.setReadOnly(True)
        self.employee_rank_edit.setMinimumWidth(350)

        self.employee_group_edit = QLineEdit()
        self.employee_group_edit.setReadOnly(True)
        self.employee_group_edit.setMinimumWidth(350)

        self.employee_position_edit = QLineEdit()
        self.employee_position_edit.setReadOnly(True)
        self.employee_position_edit.setMinimumWidth(350)

        form_layout.addRow(QLabel("Nama"), self.employee_combo)
        form_layout.addRow(QLabel("NIP"), self.employee_nip_edit)
        form_layout.addRow(QLabel("Pangkat"), self.employee_rank_edit)
        form_layout.addRow(QLabel("Golongan"), self.employee_group_edit)
        form_layout.addRow(QLabel("Jabatan"), self.employee_position_edit)

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.master_data_hint = QLabel("")
        self.master_data_hint.setProperty("role", "hint")
        self.master_data_hint.setWordWrap(True)

        self.generate_activity_button = QPushButton("Buat Kalender")
        self.generate_activity_button.setToolTip("Membangun daftar tanggal untuk periode terpilih")

        self.show_preview_button = QPushButton("Lihat Preview →")
        self.show_preview_button.setObjectName("primary")
        self.show_preview_button.setToolTip("Menuju halaman Preview untuk membuat dokumen")

        buttons_layout.addWidget(self.master_data_hint)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.generate_activity_button)
        buttons_layout.addWidget(self.show_preview_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.generate_activity_button.clicked.connect(self.sync_activity_page)
        self.show_preview_button.clicked.connect(self._on_show_preview)
        self.month_combo.currentIndexChanged.connect(self._on_period_changed)
        self.year_spinbox.valueChanged.connect(self._on_period_changed)
        self.signer_combo.currentIndexChanged.connect(self._update_signer_details)
        self.employee_combo.currentIndexChanged.connect(self._update_employee_details)
        self.template_combo.currentIndexChanged.connect(self._on_template_changed)
        self.holiday_name_edit.textChanged.connect(lambda _text: self._clear_invalid(self.holiday_name_edit))
        self.leave_type_edit.textChanged.connect(lambda _text: self._clear_invalid(self.leave_type_edit))
        self.add_holiday_button.clicked.connect(self._add_holiday)
        self.pick_holiday_dates_button.clicked.connect(self._pick_holiday_dates)
        self.remove_holiday_button.clicked.connect(lambda: self._remove_selected_entry(self.holiday_table))
        self.reset_holidays_button.clicked.connect(self._reset_holidays)
        self.add_leave_button.clicked.connect(self._add_leave)
        self.pick_leave_dates_button.clicked.connect(self._pick_leave_dates)
        self.remove_leave_button.clicked.connect(lambda: self._remove_selected_entry(self.leave_table))
        self.reset_leaves_button.clicked.connect(self._reset_leaves)

    def refresh_master_data(self) -> None:
        self._refresh_template_combo()

        signers = self.signer_repository.get_all()
        employees = self.employee_repository.get_all()

        self.signer_combo.clear()
        self.signer_combo.addItems([signer.name for signer in signers])

        self.employee_combo.clear()
        self.employee_combo.addItems([employee.name for employee in employees])

        self._update_signer_details()
        self._update_employee_details()

        if not signers or not employees:
            missing = []
            if not signers:
                missing.append("penandatangan")
            if not employees:
                missing.append("pegawai")
            self.master_data_hint.setText(
                f"Data {', '.join(missing)} belum tersedia. Lengkapi di halaman Pengaturan terlebih dahulu."
            )
        else:
            self.master_data_hint.setText("")

    def _on_show_preview(self) -> None:
        self.show_preview_requested.emit()

    def _refresh_template_combo(self) -> None:
        active_id = self.report_state.template.id
        self.template_combo.blockSignals(True)
        self.template_combo.clear()
        for template in self.template_registry.all():
            self.template_combo.addItem(template.name, template.id)
            if template.id == active_id:
                self.template_combo.setCurrentIndex(self.template_combo.count() - 1)
        self.template_combo.blockSignals(False)

    def sync_template_selection(self) -> None:
        template = self.template_registry.get_active()
        self.report_state.template = template
        self._refresh_template_combo()

    def _on_template_changed(self) -> None:
        template_id = self.template_combo.currentData()
        template = self.template_registry.get(template_id)
        if template is None:
            return
        self.template_registry.set_active(template_id)
        self.report_state.template = template
        self.template_changed.emit(template_id)

    def _on_period_changed(self) -> None:
        self._update_quarter()
        self._constrain_date_editors_to_period()
        self._reload_period_entries()

    def _update_quarter(self) -> None:
        month_number = self._current_month_number()
        quarter = (month_number - 1) // 3 + 1
        self.quarter_edit.setText(str(quarter))
        self.quarter_edit.setCursorPosition(0)

    def _current_month_number(self) -> int:
        return MONTHS.index(self.month_combo.currentText()) + 1

    def _current_year(self) -> int:
        return self.year_spinbox.value()

    def _constrain_date_editors_to_period(self) -> None:
        """Keep the libur/cuti date pickers inside the selected month so the
        calendar follows the period instead of drifting into other months."""
        year = self._current_year()
        month_number = self._current_month_number()
        _, last_day = calendar.monthrange(year, month_number)
        first = QDate(year, month_number, 1)
        last = QDate(year, month_number, last_day)

        for editor in (
            self.holiday_start_date_edit,
            self.holiday_end_date_edit,
            self.leave_start_date_edit,
            self.leave_end_date_edit,
        ):
            editor.setDateRange(first, last)
            editor.setDate(first)

    def _reload_period_entries(self) -> None:
        """Repopulate the libur/cuti tables with only the selected month's rows."""
        year = self._current_year()
        month_number = self._current_month_number()
        self._populate_entry_table(self.holiday_table, self.holiday_repository.get_all(), "name", year, month_number)
        self._populate_entry_table(self.leave_table, self.leave_repository.get_all(), "leave_type", year, month_number)

    def _populate_entry_table(
        self,
        table: QTableWidget,
        entries: list,
        label_attr: str,
        year: int,
        month_number: int,
    ) -> None:
        table.setRowCount(0)
        for entry in entries:
            if entry.date.year == year and entry.date.month == month_number:
                self._add_entry_row(table, entry.date, getattr(entry, label_attr))

    def _create_entry_table(self) -> AutoHeightTable:
        table = AutoHeightTable()
        table.setColumnCount(2)
        table.setHorizontalHeaderLabels(("Tanggal", "Keterangan"))
        table.setAlternatingRowColors(True)
        table.setShowGrid(False)
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.horizontalHeader().setSectionResizeMode(DATE_COLUMN_INDEX, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(LABEL_COLUMN_INDEX, QHeaderView.Stretch)
        return table

    def _require_label(self, edit: QLineEdit, message: str) -> bool:
        """Highlight an empty required field and tell the user why the action
        did nothing, instead of silently ignoring the click."""
        if edit.text().strip():
            return True
        edit.setFocus()
        edit.selectAll()
        edit.setStyleSheet("border: 1px solid #C0392B;")
        self.message_requested.emit(message)
        return False

    def _clear_invalid(self, edit: QLineEdit) -> None:
        if edit.styleSheet():
            edit.setStyleSheet("")

    def _add_holiday(self) -> None:
        if not self._require_label(
            self.holiday_name_edit, "Isi keterangan hari libur terlebih dahulu."
        ):
            return
        name = self.holiday_name_edit.text().strip()
        self._add_entry_range(
            self.holiday_repository,
            self.holiday_start_date_edit.date().toPython(),
            self.holiday_end_date_edit.date().toPython(),
            name,
        )
        self.holiday_name_edit.clear()

    def _add_leave(self) -> None:
        if not self._require_label(
            self.leave_type_edit, "Isi jenis cuti terlebih dahulu."
        ):
            return
        leave_type = self.leave_type_edit.text().strip()
        self._add_entry_range(
            self.leave_repository,
            self.leave_start_date_edit.date().toPython(),
            self.leave_end_date_edit.date().toPython(),
            leave_type,
        )
        self.leave_type_edit.clear()

    def _add_entry_range(self, repository, start_date, end_date, label: str) -> None:
        """Persist one entry per date in [start, end] immediately (auto-save)."""
        if end_date < start_date:
            start_date, end_date = end_date, start_date

        current_date = start_date
        while current_date <= end_date:
            record = (
                Holiday(date=current_date, name=label)
                if isinstance(repository, HolidayRepository)
                else Leave(date=current_date, leave_type=label)
            )
            repository.add(record)
            current_date += datetime.timedelta(days=1)

        self._reload_period_entries()

    def _pick_holiday_dates(self) -> None:
        if not self._require_label(
            self.holiday_name_edit, "Isi keterangan hari libur terlebih dahulu."
        ):
            return
        name = self.holiday_name_edit.text().strip()
        self._pick_dates(self.holiday_repository, name)

    def _pick_leave_dates(self) -> None:
        if not self._require_label(
            self.leave_type_edit, "Isi jenis cuti terlebih dahulu."
        ):
            return
        leave_type = self.leave_type_edit.text().strip()
        self._pick_dates(self.leave_repository, leave_type)

    def _pick_dates(self, repository, label: str) -> None:
        dialog = MultiDateDialog(self._current_year(), self._current_month_number(), self)
        if dialog.exec() == QDialog.Accepted:
            for entry_date in dialog.selected_dates():
                record = (
                    Holiday(date=entry_date, name=label)
                    if isinstance(repository, HolidayRepository)
                    else Leave(date=entry_date, leave_type=label)
                )
                repository.add(record)
            self._reload_period_entries()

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
            f"Hapus semua data {section_name} pada periode terpilih? Perubahan langsung disimpan.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            for row in range(table.rowCount()):
                entry_date = table.item(row, DATE_COLUMN_INDEX).data(Qt.UserRole)
                repository = (
                    self.holiday_repository
                    if table is self.holiday_table
                    else self.leave_repository
                )
                repository.delete_by_date(entry_date)
            table.setRowCount(0)

    def _remove_selected_entry(self, table: QTableWidget) -> None:
        row = table.currentRow()
        if row < 0:
            return
        entry_date = table.item(row, DATE_COLUMN_INDEX).data(Qt.UserRole)
        table.removeRow(row)
        repository = (
            self.holiday_repository
            if table is self.holiday_table
            else self.leave_repository
        )
        repository.delete_by_date(entry_date)

    def _add_entry_row(self, table: QTableWidget, entry_date, label: str) -> None:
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

    def _update_signer_details(self) -> None:
        signers = self.signer_repository.get_all()
        index = self.signer_combo.currentIndex()

        if not signers or index < 0:
            self.signer_position_edit.clear()
            self.signer_rank_edit.clear()
            self.signer_nip_edit.clear()
            return

        signer = signers[index]
        self.signer_position_edit.setText(signer.position)
        self.signer_position_edit.setCursorPosition(0)
        self.signer_rank_edit.setText(signer.rank)
        self.signer_rank_edit.setCursorPosition(0)
        self.signer_nip_edit.setText(signer.nip)
        self.signer_nip_edit.setCursorPosition(0)

    def _update_employee_details(self) -> None:
        employees = self.employee_repository.get_all()
        index = self.employee_combo.currentIndex()

        if not employees or index < 0:
            self.employee_nip_edit.clear()
            self.employee_rank_edit.clear()
            self.employee_group_edit.clear()
            self.employee_position_edit.clear()
            return

        employee = employees[index]
        self.employee_nip_edit.setText(employee.nip)
        self.employee_nip_edit.setCursorPosition(0)
        self.employee_rank_edit.setText(employee.rank)
        self.employee_rank_edit.setCursorPosition(0)
        self.employee_group_edit.setText(employee.group)
        self.employee_group_edit.setCursorPosition(0)
        self.employee_position_edit.setText(employee.position)
        self.employee_position_edit.setCursorPosition(0)

    def _get_input_data(self) -> InputData:
        return {
            "month": self.month_combo.currentText(),
            "year": self.year_spinbox.value(),
            "document_number": self.document_number_edit.text(),
            "output_folder": self.app_settings_repository.get_default_output_folder(),
            "holidays": self.holiday_repository.get_all(),
            "leaves": self.leave_repository.get_all(),
            "template_id": self.report_state.template.id,
            "signer_name": self.signer_combo.currentText(),
            "signer_position": self.signer_position_edit.text(),
            "signer_rank": self.signer_rank_edit.text(),
            "signer_nip": self.signer_nip_edit.text(),
            "employee_name": self.employee_combo.currentText(),
            "employee_nip": self.employee_nip_edit.text(),
            "employee_rank": self.employee_rank_edit.text(),
            "employee_group": self.employee_group_edit.text(),
            "employee_position": self.employee_position_edit.text(),
            "quarter": int(self.quarter_edit.text()),
            "signing_date": self.signing_date_edit.text(),
        }

    def sync_activity_page(self) -> None:
        data = self._get_input_data()
        records = self.activity_planner.build(data)
        self._restore_entered_counts(records)
        self.report_state.input_data = data
        self.report_state.activity_records = records
        self.activity_generated.emit(records, self.report_state.template)

    def _restore_entered_counts(self, records: list) -> None:
        previous_by_date = {record.date: record for record in self.report_state.activity_records}

        for record in records:
            previous = previous_by_date.get(record.date)
            if previous is None:
                continue

            record.counts = dict(previous.counts)
