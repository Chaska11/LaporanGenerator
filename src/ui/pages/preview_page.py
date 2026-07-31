from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from services.document_generator import DocumentGenerator
from utils.report_state import ReportState


class PreviewPage(QWidget):
    def __init__(
        self,
        report_state: ReportState,
        document_generator: DocumentGenerator,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.report_state = report_state
        self.document_generator = document_generator

        layout = QVBoxLayout(self)

        title = QLabel("Preview Dokumen")
        layout.addWidget(title)

        layout.addWidget(self._create_preview_group())

        layout.addStretch()

        layout.addLayout(self._create_buttons())

        self._connect_signals()

    def _create_preview_group(self) -> QGroupBox:
        group_box = QGroupBox("Preview")

        group_layout = QVBoxLayout(group_box)
        self.status_label = QLabel("Preview dokumen akan tersedia setelah proses generate.")
        group_layout.addWidget(self.status_label)

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.docx_button = QPushButton("Simpan DOCX")
        self.pdf_button = QPushButton("Simpan PDF")

        buttons_layout.addStretch()
        buttons_layout.addWidget(self.docx_button)
        buttons_layout.addWidget(self.pdf_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.docx_button.clicked.connect(self._on_save_docx)
        self.pdf_button.clicked.connect(self._on_save_pdf)

    def _validate_input(self) -> bool:
        if not self.report_state.has_output_folder():
            QMessageBox.warning(
                self,
                "Input Belum Lengkap",
                "Silakan pilih folder output di halaman Input terlebih dahulu.",
            )
            return False

        return True

    def _on_save_docx(self) -> None:
        if not self._validate_input():
            return

        try:
            output_path = self.document_generator.generate_docx(
                self.report_state.input_data,
                self.report_state.activity_records,
            )
        except Exception as error:
            QMessageBox.critical(self, "Generate Gagal", f"Gagal membuat dokumen.\n\n{error}")
        else:
            self.status_label.setText(f"DOCX terakhir dibuat:\n{output_path}")
            QMessageBox.information(self, "Generate Berhasil", f"Dokumen berhasil dibuat.\n\nLokasi:\n{output_path}")

    def _on_save_pdf(self) -> None:
        if not self._validate_input():
            return

        try:
            output_path = self.document_generator.generate_pdf(
                self.report_state.input_data,
                self.report_state.activity_records,
            )
        except Exception as error:
            QMessageBox.critical(self, "Generate Gagal", f"Gagal membuat dokumen.\n\n{error}")
        else:
            self.status_label.setText(f"PDF terakhir dibuat:\n{output_path}")
            QMessageBox.information(self, "Generate Berhasil", f"Dokumen berhasil dibuat.\n\nLokasi:\n{output_path}")
