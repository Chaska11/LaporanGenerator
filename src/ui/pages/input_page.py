import datetime

from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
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
        layout.addWidget(self._create_group_box("Informasi Dokumen"))
        layout.addWidget(self._create_group_box("Lokasi Output"))

        layout.addStretch()

        layout.addLayout(self._create_buttons())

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

    def _create_group_box(self, title: str) -> QGroupBox:
        group_box = QGroupBox(title)

        group_layout = QVBoxLayout(group_box)
        group_layout.addWidget(QLabel("Coming Soon"))

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        docx_button = QPushButton("Generate DOCX")
        pdf_button = QPushButton("Generate PDF")

        buttons_layout.addStretch()
        buttons_layout.addWidget(docx_button)
        buttons_layout.addWidget(pdf_button)

        return buttons_layout