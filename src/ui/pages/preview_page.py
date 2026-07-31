import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.app_settings_repository import AppSettingsRepository
from services.document_generator import DocumentGenerator
from services.summary_calculator import SummaryCalculator
from ui.widgets.page_header import PageHeader
from utils.constants import CATEGORY_COLUMNS, QUARTER_ROMAN
from utils.report_state import ReportState

# Content-fallback table (mirrors the Activity page / Word template layout).
PREVIEW_HEADERS = (
    "TGL",
    "Resep Individual",
    "UDD",
    "Terima & Simpan Perbekalan",
    "Cek Stok Narkotika & OOT",
    "Trolly Emergency",
    "Monitoring Suhu",
)
DATE_COLUMN_INDEX = 0
TOTAL_BACKGROUND_COLOR = QColor("#D9D9D9")
BLOCKED_BACKGROUND_COLOR = QColor("#3D5A80")
BLOCKED_TEXT_COLOR = QColor("#FFFFFF")


def open_file_natively(path: Path) -> None:
    """Open a file with the OS default app. Uses the native system launcher
    (`open` on macOS) instead of scripting Microsoft Word via AppleScript,
    which would trigger macOS automation permission prompts."""
    if sys.platform == "darwin":
        subprocess.run(["open", str(path)], check=False)
    elif os.name == "nt":
        os.startfile(str(path))
    else:
        subprocess.run(["xdg-open", str(path)], check=False)


class PreviewPage(QWidget):
    def __init__(
        self,
        report_state: ReportState,
        document_generator: DocumentGenerator,
        app_settings_repository: AppSettingsRepository,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.report_state = report_state
        self.document_generator = document_generator
        self.app_settings_repository = app_settings_repository
        self._last_save_dir: str = ""
        self._last_generated: Path | None = None
        self._pdf_document: QPdfDocument | None = None

        layout = QVBoxLayout(self)

        layout.addWidget(
            PageHeader("Preview Dokumen", "Buat dokumen DOCX/PDF dan lihat hasilnya. Lokasi penyimpanan ditanyakan saat generate.")
        )

        layout.addWidget(self._create_preview_group())
        layout.addWidget(self._create_status_label())

        layout.addLayout(self._create_buttons())

        self._connect_signals()

    def _create_preview_group(self) -> QGroupBox:
        group_box = QGroupBox("Preview")
        group_layout = QVBoxLayout(group_box)

        self.preview_stack = QStackedWidget()

        self.pdf_view = QPdfView()
        self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        self.pdf_view.setMinimumHeight(480)
        self.preview_stack.addWidget(self.pdf_view)

        self.preview_stack.addWidget(self._create_content_preview_widget())

        group_layout.addWidget(self.preview_stack)

        return group_box

    def _create_status_label(self) -> QLabel:
        self.status_label = QLabel("Preview dokumen akan tersedia setelah proses generate.")
        return self.status_label

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.docx_button = QPushButton("Generate DOCX")
        self.pdf_button = QPushButton("Generate PDF")
        self.pdf_button.setObjectName("primary")
        self.open_button = QPushButton("Buka Dokumen")
        self.open_button.setEnabled(False)

        buttons_layout.addStretch()
        buttons_layout.addWidget(self.docx_button)
        buttons_layout.addWidget(self.pdf_button)
        buttons_layout.addWidget(self.open_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.docx_button.clicked.connect(self._on_generate_docx)
        self.pdf_button.clicked.connect(self._on_generate_pdf)
        self.open_button.clicked.connect(self._on_open_document)

    def _create_content_preview_widget(self) -> QWidget:
        container = QScrollArea()
        container.setWidgetResizable(True)

        content = QWidget()
        content_layout = QVBoxLayout(content)

        self.preview_metadata_form = QFormLayout()
        content_layout.addLayout(self.preview_metadata_form)

        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(len(PREVIEW_HEADERS))
        self.preview_table.setHorizontalHeaderLabels(PREVIEW_HEADERS)
        self.preview_table.verticalHeader().setVisible(False)
        self.preview_table.setEditTriggers(QTableWidget.NoEditTriggers)
        content_layout.addWidget(self.preview_table)

        container.setWidget(content)
        return container

    def _validate_input(self) -> bool:
        if self.report_state.input_data is None or not self.report_state.activity_records:
            QMessageBox.warning(
                self,
                "Input Belum Lengkap",
                "Buat kalender dan isi data laporan di halaman Input terlebih dahulu.",
            )
            return False

        return True

    def _choose_save_path(self, file_filter: str, suggested_name: str) -> Path | None:
        start_dir = self._last_save_dir or self.app_settings_repository.get_default_output_folder() or str(Path.home())
        default_path = str(Path(start_dir) / suggested_name)

        chosen, _ = QFileDialog.getSaveFileName(
            self,
            "Pilih Lokasi Penyimpanan",
            default_path,
            file_filter,
        )
        if not chosen:
            return None

        self._last_save_dir = str(Path(chosen).parent)
        return Path(chosen)

    def _on_generate_docx(self) -> None:
        if not self._validate_input():
            return

        data = self.report_state.input_data
        records = self.report_state.activity_records
        target = self._choose_save_path("Word Document (*.docx)", self.document_generator.output_filename(data))
        if target is None:
            return

        try:
            self.document_generator.generate_docx(data, records, target)
        except Exception as error:
            QMessageBox.critical(self, "Generate Gagal", f"Gagal membuat dokumen.\n\n{error}")
            return

        self._last_generated = target
        self.open_button.setEnabled(True)
        # Native in-memory preview only — never invoke Microsoft Word in the
        # background (macOS treats that as automation and prompts for
        # permission).
        self._show_content_preview()
        self.status_label.setText(f"DOCX tersimpan:\n{target}")
        QMessageBox.information(self, "Generate Berhasil", f"Dokumen berhasil dibuat.\n\nLokasi:\n{target}")

    def _on_generate_pdf(self) -> None:
        if not self._validate_input():
            return

        data = self.report_state.input_data
        records = self.report_state.activity_records
        suggested = self.document_generator.output_filename(data).replace(".docx", ".pdf")
        target = self._choose_save_path("PDF Document (*.pdf)", suggested)
        if target is None:
            return

        try:
            self.document_generator.generate_pdf(data, records, target)
        except Exception as error:
            self._show_content_preview()
            self.status_label.setText("Gagal membuat PDF (LibreOffice diperlukan); DOCX tetap tersimpan.")
            QMessageBox.critical(
                self,
                "Generate Gagal",
                f"Gagal membuat PDF. DOCX mungkin tetap tersimpan.\n\n{error}",
            )
            return

        self._last_generated = target
        self.open_button.setEnabled(True)
        self._show_pdf_preview(target)
        self.status_label.setText(f"PDF tersimpan:\n{target}")
        QMessageBox.information(self, "Generate Berhasil", f"Dokumen berhasil dibuat.\n\nLokasi:\n{target}")

    def _on_open_document(self) -> None:
        if self._last_generated is None or not self._last_generated.exists():
            self.open_button.setEnabled(False)
            return

        # Native OS launcher; no AppleScript / cross-app automation.
        open_file_natively(self._last_generated)

    def _show_pdf_preview(self, pdf_path: Path) -> None:
        self._pdf_document = QPdfDocument(self)
        self._pdf_document.load(str(pdf_path))
        self.pdf_view.setDocument(self._pdf_document)
        self.preview_stack.setCurrentWidget(self.pdf_view)

    def _show_content_preview(self) -> None:
        self._build_content_preview()
        self.preview_stack.setCurrentIndex(1)

    def _build_content_preview(self) -> None:
        data = self.report_state.input_data
        records = self.report_state.activity_records

        self._clear_metadata_rows()
        if data:
            metadata = (
                ("Periode", f"{data['month']} {data['year']}"),
                ("Triwulan", f"{QUARTER_ROMAN[data['quarter']]}"),
                (
                    "Penandatangan",
                    f"{data['signer_name']} — {data['signer_position']}, {data['signer_rank']}, NIP {data['signer_nip']}",
                ),
                (
                    "Pegawai",
                    f"{data['employee_name']} — NIP {data['employee_nip']}, {data['employee_rank']}, {data['employee_group']}",
                ),
                ("Tanggal TTD", data["signing_date"]),
            )
            for label, value in metadata:
                self.preview_metadata_form.addRow(QLabel(label), QLabel(value))

        self.preview_table.setRowCount(0)
        self.preview_table.setRowCount(len(records) + 1)

        for row, record in enumerate(records):
            self.preview_table.setItem(row, DATE_COLUMN_INDEX, self._table_item(str(record.day)))

            status = DocumentGenerator._status_label(record)
            if status:
                item = self._table_item(status)
                item.setTextAlignment(Qt.AlignCenter)
                item.setBackground(BLOCKED_BACKGROUND_COLOR)
                item.setForeground(BLOCKED_TEXT_COLOR)
                first_column = min(CATEGORY_COLUMNS)
                self.preview_table.setItem(row, first_column, item)
                self.preview_table.setSpan(row, first_column, 1, len(CATEGORY_COLUMNS))
            else:
                for column_index, field_name in CATEGORY_COLUMNS.items():
                    value = getattr(record, field_name)
                    item = self._table_item(str(value) if value else "")
                    item.setTextAlignment(Qt.AlignCenter)
                    self.preview_table.setItem(row, column_index, item)

        totals = SummaryCalculator().calculate(records)
        total_row = len(records)
        label_item = self._table_item("TOTAL", bold=True)
        self.preview_table.setItem(total_row, DATE_COLUMN_INDEX, label_item)
        for column_index, field_name in CATEGORY_COLUMNS.items():
            item = self._table_item(str(totals[field_name]), bold=True)
            item.setTextAlignment(Qt.AlignCenter)
            self.preview_table.setItem(total_row, column_index, item)

    def _clear_metadata_rows(self) -> None:
        while self.preview_metadata_form.rowCount() > 0:
            self.preview_metadata_form.removeRow(0)

    def _table_item(self, text: str, bold: bool = False) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)
        if bold:
            item.setBackground(TOTAL_BACKGROUND_COLOR)
            font = item.font()
            font.setBold(True)
            item.setFont(font)
        return item
