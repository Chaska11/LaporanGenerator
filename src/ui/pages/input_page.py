import datetime

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from models.input_data import InputData
from services.activity_planner import ActivityPlanner
from services.app_settings_repository import AppSettingsRepository
from services.document_generator import DocumentGenerator
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from utils.constants import MONTHS
from utils.report_state import ReportState


class InputPage(QWidget):
    activity_generated = Signal(list)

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

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        outer_layout.addWidget(scroll_area)

        content = QWidget()
        layout = QVBoxLayout(content)

        title = QLabel("Input Laporan")
        layout.addWidget(title)

        layout.addWidget(self._create_period_group())
        layout.addWidget(self._create_document_info_group())
        layout.addWidget(self._create_signer_group())
        layout.addWidget(self._create_employee_group())
        layout.addWidget(self._create_output_location_group())

        layout.addStretch()

        layout.addLayout(self._create_buttons())

        scroll_area.setWidget(content)

        self._connect_signals()
        self._update_quarter()
        self.refresh_master_data()

    def _create_period_group(self) -> QGroupBox:
        group_box = QGroupBox("Periode")

        form_layout = QFormLayout(group_box)

        self.month_combo = QComboBox()
        self.month_combo.addItems(MONTHS)

        self.year_spinbox = QSpinBox()
        self.year_spinbox.setMinimum(2000)
        self.year_spinbox.setMaximum(2100)
        self.year_spinbox.setValue(datetime.date.today().year)

        self.quarter_edit = QLineEdit()
        self.quarter_edit.setReadOnly(True)

        form_layout.addRow(QLabel("Bulan"), self.month_combo)
        form_layout.addRow(QLabel("Tahun"), self.year_spinbox)
        form_layout.addRow(QLabel("Triwulan"), self.quarter_edit)

        return group_box

    def _create_document_info_group(self) -> QGroupBox:
        group_box = QGroupBox("Informasi Dokumen")

        form_layout = QFormLayout(group_box)

        self.document_number_edit = QLineEdit()
        self.document_number_edit.setReadOnly(True)
        self.document_number_edit.setPlaceholderText("Akan diisi setelah upload ke SRIKANDI")

        self.signing_date_edit = QLineEdit()
        self.signing_date_edit.setPlaceholderText("Contoh: 31 Juli 2026")

        form_layout.addRow(QLabel("Nomor Surat"), self.document_number_edit)
        form_layout.addRow(QLabel("Tanggal TTD"), self.signing_date_edit)

        return group_box

    def _create_signer_group(self) -> QGroupBox:
        group_box = QGroupBox("Penandatangan")

        form_layout = QFormLayout(group_box)

        self.signer_combo = QComboBox()

        self.signer_position_edit = QLineEdit()
        self.signer_position_edit.setReadOnly(True)
        self.signer_rank_edit = QLineEdit()
        self.signer_rank_edit.setReadOnly(True)
        self.signer_nip_edit = QLineEdit()
        self.signer_nip_edit.setReadOnly(True)

        form_layout.addRow(QLabel("Nama"), self.signer_combo)
        form_layout.addRow(QLabel("Jabatan"), self.signer_position_edit)
        form_layout.addRow(QLabel("Pangkat"), self.signer_rank_edit)
        form_layout.addRow(QLabel("NIP"), self.signer_nip_edit)

        return group_box

    def _create_employee_group(self) -> QGroupBox:
        group_box = QGroupBox("Pegawai yang Direkap")

        form_layout = QFormLayout(group_box)

        self.employee_combo = QComboBox()

        self.employee_nip_edit = QLineEdit()
        self.employee_nip_edit.setReadOnly(True)
        self.employee_rank_edit = QLineEdit()
        self.employee_rank_edit.setReadOnly(True)
        self.employee_group_edit = QLineEdit()
        self.employee_group_edit.setReadOnly(True)
        self.employee_position_edit = QLineEdit()
        self.employee_position_edit.setReadOnly(True)

        form_layout.addRow(QLabel("Nama"), self.employee_combo)
        form_layout.addRow(QLabel("NIP"), self.employee_nip_edit)
        form_layout.addRow(QLabel("Pangkat"), self.employee_rank_edit)
        form_layout.addRow(QLabel("Golongan"), self.employee_group_edit)
        form_layout.addRow(QLabel("Jabatan"), self.employee_position_edit)

        return group_box

    def _create_output_location_group(self) -> QGroupBox:
        group_box = QGroupBox("Lokasi Output")

        form_layout = QFormLayout(group_box)

        self.output_folder_edit = QLineEdit()
        self.output_folder_edit.setReadOnly(True)
        self.output_folder_edit.setPlaceholderText("Belum dipilih")

        self.select_folder_button = QPushButton("Pilih Folder")

        folder_widget = QWidget()
        folder_layout = QHBoxLayout(folder_widget)
        folder_layout.setContentsMargins(0, 0, 0, 0)
        folder_layout.addWidget(self.output_folder_edit)
        folder_layout.addWidget(self.select_folder_button)

        form_layout.addRow(QLabel("Folder Output"), folder_widget)

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.generate_activity_button = QPushButton("Buat Kalender")
        self.generate_docx_button = QPushButton("Generate DOCX")
        self.generate_pdf_button = QPushButton("Generate PDF")

        buttons_layout.addWidget(self.generate_activity_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.generate_docx_button)
        buttons_layout.addWidget(self.generate_pdf_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.select_folder_button.clicked.connect(self._select_output_folder)
        self.generate_activity_button.clicked.connect(self.sync_activity_page)
        self.generate_docx_button.clicked.connect(self._on_generate_docx)
        self.generate_pdf_button.clicked.connect(self._on_generate_pdf)
        self.month_combo.currentIndexChanged.connect(self._update_quarter)
        self.signer_combo.currentIndexChanged.connect(self._update_signer_details)
        self.employee_combo.currentIndexChanged.connect(self._update_employee_details)

    def refresh_master_data(self) -> None:
        self.signer_combo.clear()
        self.signer_combo.addItems([signer.name for signer in self.signer_repository.get_all()])

        self.employee_combo.clear()
        self.employee_combo.addItems([employee.name for employee in self.employee_repository.get_all()])

        self._update_signer_details()
        self._update_employee_details()

        if not self.output_folder_edit.text():
            default_folder = self.app_settings_repository.get_default_output_folder()
            if default_folder:
                self.output_folder_edit.setText(default_folder)

    def _select_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Pilih Folder")

        if folder:
            self.output_folder_edit.setText(folder)

    def _update_quarter(self) -> None:
        month_number = MONTHS.index(self.month_combo.currentText()) + 1
        quarter = (month_number - 1) // 3 + 1
        self.quarter_edit.setText(str(quarter))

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
        self.signer_rank_edit.setText(signer.rank)
        self.signer_nip_edit.setText(signer.nip)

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
        self.employee_rank_edit.setText(employee.rank)
        self.employee_group_edit.setText(employee.group)
        self.employee_position_edit.setText(employee.position)

    def _get_input_data(self) -> InputData:
        return {
            "month": self.month_combo.currentText(),
            "year": self.year_spinbox.value(),
            "document_number": self.document_number_edit.text(),
            "output_folder": self.output_folder_edit.text(),
            "holidays": self.holiday_repository.get_all(),
            "leaves": self.leave_repository.get_all(),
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
        self.activity_generated.emit(records)

    def _restore_entered_counts(self, records: list) -> None:
        # Rebuilding the calendar (e.g. after adding a new holiday in
        # Settings) must not wipe numbers the user already typed in for
        # the same date.
        previous_by_date = {record.date: record for record in self.report_state.activity_records}

        for record in records:
            previous = previous_by_date.get(record.date)
            if previous is None:
                continue

            record.resep_individual = previous.resep_individual
            record.unit_dose_dispensing = previous.unit_dose_dispensing
            record.monitoring_suhu_kelembaban = previous.monitoring_suhu_kelembaban
            record.serah_terima_narkotika = previous.serah_terima_narkotika
            record.terima_simpan_fpo = previous.terima_simpan_fpo

    def _on_generate_docx(self) -> None:
        if not self._validate_input():
            return

        data, activity_records = self.get_current_data()

        try:
            output_path = self.document_generator.generate_docx(data, activity_records)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Generate Gagal",
                f"Gagal membuat dokumen.\n\n{error}",
            )
        else:
            QMessageBox.information(
                self,
                "Generate Berhasil",
                f"Dokumen berhasil dibuat.\n\nLokasi:\n{output_path}",
            )

    def _on_generate_pdf(self) -> None:
        if not self._validate_input():
            return

        data, activity_records = self.get_current_data()

        try:
            output_path = self.document_generator.generate_pdf(data, activity_records)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Generate Gagal",
                f"Gagal membuat dokumen.\n\n{error}",
            )
        else:
            QMessageBox.information(
                self,
                "Generate Berhasil",
                f"Dokumen berhasil dibuat.\n\nLokasi:\n{output_path}",
            )

    def get_current_data(self) -> tuple:
        self.sync_activity_page()
        return self.report_state.input_data, self.report_state.activity_records

    def validate_input(self) -> bool:
        return self._validate_input()

    def _validate_input(self) -> bool:
        if not self.output_folder_edit.text():
            QMessageBox.warning(
                self,
                "Input Belum Lengkap",
                "Silakan pilih folder output terlebih dahulu.",
            )
            return False

        return True
