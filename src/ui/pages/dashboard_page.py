from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.signer_repository import SignerRepository

WORKFLOW_STEPS = (
    "1. Atur data master (Pegawai, Penandatangan, Hari Libur, Cuti) di halaman Settings.",
    "2. Pilih bulan, tahun, dan data laporan di halaman Input.",
    "3. Isi jumlah kegiatan harian di halaman Activity.",
    "4. Tinjau lalu buat dokumen DOCX/PDF di halaman Preview.",
)


class DashboardPage(QWidget):
    def __init__(
        self,
        employee_repository: EmployeeRepository,
        signer_repository: SignerRepository,
        holiday_repository: HolidayRepository,
        leave_repository: LeaveRepository,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.employee_repository = employee_repository
        self.signer_repository = signer_repository
        self.holiday_repository = holiday_repository
        self.leave_repository = leave_repository

        layout = QVBoxLayout(self)

        title = QLabel("Dashboard")
        layout.addWidget(title)

        subtitle = QLabel("Aplikasi Pembuat Laporan Kegiatan Bulanan Farmasi")
        layout.addWidget(subtitle)

        layout.addWidget(self._create_guide_group())
        layout.addWidget(self._create_summary_group())
        layout.addLayout(self._create_shortcut_buttons())

        layout.addStretch()

    def _create_guide_group(self) -> QGroupBox:
        group_box = QGroupBox("Langkah Penggunaan")

        layout = QVBoxLayout(group_box)
        for step in WORKFLOW_STEPS:
            layout.addWidget(QLabel(step))

        return group_box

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
        self.employee_count_label.setText(str(len(self.employee_repository.get_all())))
        self.signer_count_label.setText(str(len(self.signer_repository.get_all())))
        self.holiday_count_label.setText(str(len(self.holiday_repository.get_all())))
        self.leave_count_label.setText(str(len(self.leave_repository.get_all())))
