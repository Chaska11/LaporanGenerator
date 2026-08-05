import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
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
from services.template_registry import BUILTIN_TEMPLATE_ID, TemplateRegistry
from ui.widgets.page_header import PageHeader
from utils.constants import MONTHS
from utils.report_state import ReportState


class InputPage(QWidget):
    activity_generated = Signal(list, object)
    show_preview_requested = Signal()
    delete_template_requested = Signal(str)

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
        outer_layout.addWidget(scroll_area)

        content = QWidget()
        layout = QVBoxLayout(content)

        layout.addWidget(
            PageHeader("Input Laporan", "Pilih periode laporan, penandatangan, dan pegawai yang direkap.")
        )

        layout.addWidget(self._create_period_group())
        layout.addWidget(self._create_template_group())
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

    def _create_template_group(self) -> QGroupBox:
        group_box = QGroupBox("Template Laporan")

        form_layout = QFormLayout(group_box)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form_layout.setFormAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.template_combo = QComboBox()
        self.template_combo.setToolTip("Format tabel kegiatan dan kop surat yang dipakai laporan")
        self.template_combo.setMinimumWidth(350)

        self.delete_template_button = QPushButton("Hapus Template")
        self.delete_template_button.setToolTip("Menghapus template impor beserta file .docx sumbernya")
        self.delete_template_button.setEnabled(False)

        template_row = QHBoxLayout()
        template_row.addWidget(self.template_combo, 1)
        template_row.addWidget(self.delete_template_button)

        form_layout.addRow(QLabel("Template"), template_row)

        self.delete_template_button.clicked.connect(self._request_delete_template)

        return group_box

    def _request_delete_template(self) -> None:
        template_id = self.template_combo.currentData()
        if template_id:
            self.delete_template_requested.emit(template_id)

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

    def _create_output_location_group(self) -> QGroupBox:
        group_box = QGroupBox("Lokasi Output")

        form_layout = QFormLayout(group_box)
        form_layout.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form_layout.setFormAlignment(Qt.AlignHCenter | Qt.AlignTop)

        self.output_folder_edit = QLineEdit()
        self.output_folder_edit.setReadOnly(True)
        self.output_folder_edit.setPlaceholderText("Belum diatur")
        self.output_folder_edit.setMinimumWidth(350)

        form_layout.addRow(QLabel("Folder Default"), self.output_folder_edit)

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
        self.month_combo.currentIndexChanged.connect(self._update_quarter)
        self.signer_combo.currentIndexChanged.connect(self._update_signer_details)
        self.employee_combo.currentIndexChanged.connect(self._update_employee_details)
        self.template_combo.currentIndexChanged.connect(self._on_template_changed)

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

        default_folder = self.app_settings_repository.get_default_output_folder()
        self.output_folder_edit.setText(default_folder)
        self.output_folder_edit.setCursorPosition(0)

        if not signers or not employees:
            missing = []
            if not signers:
                missing.append("penandatangan")
            if not employees:
                missing.append("pegawai")
            self.master_data_hint.setText(
                f"Data {', '.join(missing)} belum tersedia. Lengkapi di halaman Settings terlebih dahulu."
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
        self._update_delete_button_state()

    def _update_delete_button_state(self) -> None:
        template_id = self.template_combo.currentData()
        self.delete_template_button.setEnabled(
            template_id is not None and template_id != BUILTIN_TEMPLATE_ID
        )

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
        self._update_delete_button_state()

    def _update_quarter(self) -> None:
        month_number = MONTHS.index(self.month_combo.currentText()) + 1
        quarter = (month_number - 1) // 3 + 1
        self.quarter_edit.setText(str(quarter))
        self.quarter_edit.setCursorPosition(0)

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
            "output_folder": self.output_folder_edit.text(),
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