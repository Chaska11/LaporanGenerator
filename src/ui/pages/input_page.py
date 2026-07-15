import datetime

from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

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
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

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

        month_combo = QComboBox()
        month_combo.addItems(MONTHS)

        year_spinbox = QSpinBox()
        year_spinbox.setMinimum(2000)
        year_spinbox.setMaximum(2100)
        year_spinbox.setValue(datetime.date.today().year)

        form_layout.addRow(QLabel("Bulan"), month_combo)
        form_layout.addRow(QLabel("Tahun"), year_spinbox)

        return group_box

    def _create_document_info_group(self) -> QGroupBox:
        group_box = QGroupBox("Informasi Dokumen")

        form_layout = QFormLayout(group_box)

        document_number_edit = QLineEdit()
        document_number_edit.setReadOnly(True)
        document_number_edit.setPlaceholderText("Akan diisi setelah upload ke SRIKANDI")

        signer_combo = QComboBox()
        signer_combo.addItem("Belum tersedia")

        form_layout.addRow(QLabel("Nomor Surat"), document_number_edit)
        form_layout.addRow(QLabel("Penandatangan"), signer_combo)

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

        docx_button = QPushButton("Generate DOCX")
        pdf_button = QPushButton("Generate PDF")

        buttons_layout.addStretch()
        buttons_layout.addWidget(docx_button)
        buttons_layout.addWidget(pdf_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.select_folder_button.clicked.connect(self._select_output_folder)

    def _select_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Pilih Folder")

        if folder:
            self.output_folder_edit.setText(folder)