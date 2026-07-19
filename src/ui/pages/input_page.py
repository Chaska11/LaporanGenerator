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
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from services.document_generator import DocumentGenerator
from services.activity_planner import ActivityPlanner
from models.input_data import InputData
from models.holiday import Holiday
from models.leave import Leave
from models.shift import Shift
from datetime import date

# Temporary hardcoded domain data so the ActivityPlanner pipeline can be
# exercised end-to-end before real UI/JSON/SQLite input exists.
HOLIDAYS = [
    Holiday(date=date(2026, 1, 1), name="Libur Nasional"),
]
LEAVES = [
    Leave(date=date(2026, 1, 5), leave_type="Cuti"),
]
SHIFTS = [
    Shift(date=date(2026, 1, 8), shift_name="Shift Pagi"),
    Shift(date=date(2026, 1, 15), shift_name="Shift Siang"),
    Shift(date=date(2026, 1, 22), shift_name="Shift Malam"),
]

MONTHS = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)


class InputPage(QWidget):
    activity_generated = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.document_generator = DocumentGenerator()
        self.activity_planner = ActivityPlanner()
        self.activity_page = None

        layout = QVBoxLayout(self)

        title = QLabel("Input Laporan")
        layout.addWidget(title)

        layout.addWidget(self._create_period_group())
        layout.addWidget(self._create_document_info_group())
        layout.addWidget(self._create_output_location_group())

        layout.addStretch()

        layout.addLayout(self._create_buttons())

        self._connect_signals()

    def _create_period_group(self) -> QGroupBox:
        group_box = QGroupBox("Periode")

        form_layout = QFormLayout(group_box)

        self.month_combo = QComboBox()
        self.month_combo.addItems(MONTHS)

        self.year_spinbox = QSpinBox()
        self.year_spinbox.setMinimum(2000)
        self.year_spinbox.setMaximum(2100)
        self.year_spinbox.setValue(datetime.date.today().year)

        form_layout.addRow(QLabel("Bulan"), self.month_combo)
        form_layout.addRow(QLabel("Tahun"), self.year_spinbox)

        return group_box

    def _create_document_info_group(self) -> QGroupBox:
        group_box = QGroupBox("Informasi Dokumen")

        form_layout = QFormLayout(group_box)

        self.document_number_edit = QLineEdit()
        self.document_number_edit.setReadOnly(True)
        self.document_number_edit.setPlaceholderText("Akan diisi setelah upload ke SRIKANDI")

        self.signer_combo = QComboBox()
        self.signer_combo.addItem("Belum tersedia")

        form_layout.addRow(QLabel("Nomor Surat"), self.document_number_edit)
        form_layout.addRow(QLabel("Penandatangan"), self.signer_combo)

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
        self.generate_activity_button.clicked.connect(self._on_generate_activity)
        self.generate_docx_button.clicked.connect(self._on_generate_docx)
        self.generate_pdf_button.clicked.connect(self._on_generate_pdf)

    def set_activity_page(self, activity_page) -> None:
        self.activity_page = activity_page

    def _select_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Pilih Folder")

        if folder:
            self.output_folder_edit.setText(folder)

    def _get_input_data(self) -> InputData:
        return {
            "month": self.month_combo.currentText(),
            "year": self.year_spinbox.value(),
            "document_number": self.document_number_edit.text(),
            "signer": self.signer_combo.currentText(),
            "output_folder": self.output_folder_edit.text(),
            "holidays": HOLIDAYS,
            "leaves": LEAVES,
            "shifts": SHIFTS,
        }

    def _on_generate_activity(self) -> None:
        data = self._get_input_data()
        records = self.activity_planner.build(data)
        self.activity_generated.emit(records)

    def _on_generate_docx(self) -> None:
        if not self._validate_input():
            return

        data = self._get_input_data()
        activity_records = self.activity_page.get_records() if self.activity_page else []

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

        data = self._get_input_data()
        self.document_generator.generate_pdf(data)

    def _validate_input(self) -> bool:
        if not self.output_folder_edit.text():
            QMessageBox.warning(
                self,
                "Input Belum Lengkap",
                "Silakan pilih folder output terlebih dahulu.",
            )
            return False

        return True