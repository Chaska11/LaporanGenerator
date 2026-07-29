from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class PreviewPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        self.input_page = None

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

    def set_input_page(self, input_page) -> None:
        self.input_page = input_page

    def _on_save_docx(self) -> None:
        if not self.input_page or not self.input_page.validate_input():
            return

        data, activity_records = self.input_page.get_current_data()

        try:
            output_path = self.input_page.document_generator.generate_docx(data, activity_records)
        except Exception as error:
            QMessageBox.critical(self, "Generate Gagal", f"Gagal membuat dokumen.\n\n{error}")
        else:
            self.status_label.setText(f"DOCX terakhir dibuat:\n{output_path}")
            QMessageBox.information(self, "Generate Berhasil", f"Dokumen berhasil dibuat.\n\nLokasi:\n{output_path}")

    def _on_save_pdf(self) -> None:
        if not self.input_page or not self.input_page.validate_input():
            return

        data, activity_records = self.input_page.get_current_data()

        try:
            output_path = self.input_page.document_generator.generate_pdf(data, activity_records)
        except Exception as error:
            QMessageBox.critical(self, "Generate Gagal", f"Gagal membuat dokumen.\n\n{error}")
        else:
            self.status_label.setText(f"PDF terakhir dibuat:\n{output_path}")
            QMessageBox.information(self, "Generate Berhasil", f"Dokumen berhasil dibuat.\n\nLokasi:\n{output_path}")
