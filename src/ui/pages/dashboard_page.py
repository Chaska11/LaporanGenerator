from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository
from services.template_registry import BUILTIN_TEMPLATE_ID, TemplateRegistry
from ui.widgets.page_header import PageHeader

WORKFLOW_STEPS = (
    "1. Atur data master (Pegawai, Penandatangan, Hari Libur, Cuti) di halaman Settings.",
    "2. Pilih bulan, tahun, dan data laporan di halaman Input.",
    "3. Isi jumlah kegiatan harian di halaman Activity.",
    "4. Tinjau lalu buat dokumen DOCX/PDF di halaman Preview.",
)


class DashboardPage(QWidget):
    template_changed = Signal(str)
    import_template_requested = Signal()
    delete_template_requested = Signal(str)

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
        self.template_registry = TemplateRegistry(app_settings_repository)

        layout = QVBoxLayout(self)

        layout.addWidget(
            PageHeader("Dashboard", "Aplikasi Pembuat Laporan Kegiatan Bulanan Farmasi")
        )

        layout.addWidget(self._create_guide_group())
        layout.addWidget(self._create_template_group())
        layout.addWidget(self._create_summary_group())
        layout.addLayout(self._create_shortcut_buttons())

        layout.addStretch()

    def _create_guide_group(self) -> QGroupBox:
        group_box = QGroupBox("Langkah Penggunaan")

        layout = QVBoxLayout(group_box)
        for step in WORKFLOW_STEPS:
            layout.addWidget(QLabel(step))

        return group_box

    def _create_template_group(self) -> QGroupBox:
        group_box = QGroupBox("Template Laporan")

        layout = QVBoxLayout(group_box)

        combo_row = QHBoxLayout()
        self.template_combo = QComboBox()
        self.template_combo.setToolTip("Format tabel kegiatan dan kop surat yang dipakai laporan")
        self.import_template_button = QPushButton("Impor Template…")
        self.import_template_button.setToolTip("Mengimpor template laporan .docx kustom")
        self.delete_template_button = QPushButton("Hapus Template")
        self.delete_template_button.setToolTip("Menghapus template impor beserta file .docx sumbernya")
        self.delete_template_button.setEnabled(False)

        combo_row.addWidget(self.template_combo, 1)
        combo_row.addWidget(self.import_template_button)
        combo_row.addWidget(self.delete_template_button)

        layout.addLayout(combo_row)
        self.template_hint = QLabel("")
        self.template_hint.setProperty("role", "hint")
        self.template_hint.setWordWrap(True)
        layout.addWidget(self.template_hint)

        self.template_combo.currentIndexChanged.connect(self._on_template_changed)
        self.import_template_button.clicked.connect(self.import_template_requested.emit)
        self.delete_template_button.clicked.connect(self._request_delete_template)

        return group_box

    def _request_delete_template(self) -> None:
        template_id = self.template_combo.currentData()
        if template_id:
            self.delete_template_requested.emit(template_id)

    def _refresh_template_combo(self) -> None:
        active_id = self.template_registry.get_active().id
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

    def _on_template_changed(self) -> None:
        template_id = self.template_combo.currentData()
        if template_id:
            self.template_changed.emit(template_id)
        self._update_delete_button_state()

    def _create_summary_group(self) -> QGroupBox:
        group_box = QGroupBox("Ringkasan Data")

        form_layout = QFormLayout(group_box)

        self.employee_count_label = QLabel("-")
        self.signer_count_label = QLabel("-")
        self.holiday_count_label = QLabel("-")
        self.leave_count_label = QLabel("-")

        form_layout.addRow(QLabel("Jumlah Pegawai Terdaftar"), self.employee_count_label)
        form_layout.addRow(QLabel("Jumlah Penandatangan Terdaftar"), self.signer_count_label)
        form_layout.addRow(QLabel("Jumlah Hari Libur Tersimpan"), self.holiday_count_label)
        form_layout.addRow(QLabel("Jumlah Data Cuti Tersimpan"), self.leave_count_label)

        return group_box

    def _create_shortcut_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.go_settings_button = QPushButton("Buka Settings")
        self.go_input_button = QPushButton("Buka Input")

        buttons_layout.addWidget(self.go_settings_button)
        buttons_layout.addWidget(self.go_input_button)
        buttons_layout.addStretch()

        return buttons_layout

    def refresh_summary(self) -> None:
        self._refresh_template_combo()
        self.employee_count_label.setText(str(len(self.employee_repository.get_all())))
        self.signer_count_label.setText(str(len(self.signer_repository.get_all())))
        self.holiday_count_label.setText(str(len(self.holiday_repository.get_all())))
        self.leave_count_label.setText(str(len(self.leave_repository.get_all())))
