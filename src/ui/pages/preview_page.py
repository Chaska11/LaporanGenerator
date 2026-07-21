from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class PreviewPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        layout = QVBoxLayout(self)

        title = QLabel("Preview Dokumen")
        layout.addWidget(title)

        layout.addWidget(self._create_preview_group())

        layout.addStretch()

        layout.addLayout(self._create_buttons())

    def _create_preview_group(self) -> QGroupBox:
        group_box = QGroupBox("Preview")

        group_layout = QVBoxLayout(group_box)
        group_layout.addWidget(QLabel("Preview dokumen akan tersedia setelah proses generate."))

        return group_box

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        docx_button = QPushButton("Simpan DOCX")
        pdf_button = QPushButton("Simpan PDF")

        buttons_layout.addStretch()
        buttons_layout.addWidget(docx_button)
        buttons_layout.addWidget(pdf_button)

        return buttons_layout
