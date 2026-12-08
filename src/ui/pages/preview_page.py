import html as html_module
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QStackedWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from models.activity_record import ActivityRecord
from models.input_data import InputData
from services.app_settings_repository import AppSettingsRepository
from services.document_generator import DocumentGenerator
from services.summary_calculator import SummaryCalculator
from services.template_registry import BUILTIN_TEMPLATE, CATEGORY_CATALOG, TemplateDefinition
from ui.widgets.page_header import PageHeader
from utils.constants import QUARTER_ROMAN
from utils.report_state import ReportState

# ---------------------------------------------------------------------------
# HTML content preview (falls back to this when a real PDF is not available).
# Mirrors the structure of the official Word template so the preview reads
# like the final generated document.
# ---------------------------------------------------------------------------

BLOCKED_COLOR = "#3D5A80"
TOTAL_COLOR = "#D9D9D9"

EMPTY_PREVIEW_HTML = (
    "<html><body style=\"font-family:'Times New Roman'; font-size:12pt; background-color:#FFFFFF; color:#111827;\">"
    '<p style="text-align:center; color:#888888; margin-top:140px;">'
    "Preview dokumen akan tersedia setelah proses generate.</p>"
    "</body></html>"
)


def _esc(value: object) -> str:
    return html_module.escape(str(value if value is not None else ""))


def _identity_table(rows: list[tuple[str, object]]) -> str:
    body = "\n".join(
        f'<tr><td style="width:170px; color:#111827;">{_esc(label)}</td><td style="width:18px; color:#111827;">:</td><td style="color:#111827;">{_esc(value)}</td></tr>'
        for label, value in rows
    )
    return f'<table cellspacing="0" cellpadding="1" style="color:#111827;"><tbody>{body}</tbody></table>'


def _table_rows_html(records: list[ActivityRecord], template: TemplateDefinition) -> str:
    category_count = len(template.categories)
    rows: list[str] = []
    for record in records:
        day_cell = f'<td style="text-align:center; width:6%; color:#111827; border:1px solid #333333;">{record.day}</td>'
        status = DocumentGenerator._status_label(record)
        if status:
            rows.append(
                f'<tr>{day_cell}'
                f'<td colspan="{category_count}" style="text-align:center; '
                f'background-color:{BLOCKED_COLOR}; color:#FFFFFF; font-weight:bold; border:1px solid #333333;">'
                f"{_esc(status)}</td></tr>"
            )
        else:
            cells = [day_cell]
            for column in template.categories:
                value = record.counts.get(column.key, 0)
                cells.append(f'<td style="text-align:center; color:#111827; border:1px solid #333333;">{_esc(value or "")}</td>')
            rows.append("<tr>" + "".join(cells) + "</tr>")
    return "\n".join(rows)


def _totals_row_html(records: list[ActivityRecord], template: TemplateDefinition) -> str:
    totals = SummaryCalculator().calculate(records, template.category_keys())
    cells = [
        f'<td style="font-weight:bold; width:6%; background-color:{TOTAL_COLOR}; color:#000000; border:1px solid #333333; text-align:center;">TOTAL</td>'
    ]
    for column in template.categories:
        cells.append(
            f'<td style="text-align:center; font-weight:bold; background-color:{TOTAL_COLOR}; color:#000000; border:1px solid #333333;">'
            f"{totals[column.key]}</td>"
        )
    return "<tr>" + "".join(cells) + "</tr>"


def _category_header(column) -> str:
    if column.label:
        return column.label
    info = CATEGORY_CATALOG.get(column.key)
    return info.header if info else (column.key or "Kolom")


def _aligned_group_headers(template: TemplateDefinition) -> list[tuple[str, int]]:
    """Recompute group-header spans so the group row always matches the set of
    selected category columns (imported templates may omit some columns). The
    date column is never part of the category set, so it is filtered out here
    and rendered separately as a rowspanned TGL header."""
    absolute_label: dict[int, str] = {}
    cursor = 0
    for label, span in template.group_headers:
        for index in range(cursor, cursor + span):
            absolute_label[index] = label
        cursor += span

    aligned: list[list[str | int]] = []
    for column in template.categories:
        label = absolute_label.get(column.column_index) or "KATEGORI"
        if aligned and aligned[-1][0] == label:
            aligned[-1][1] += 1
        else:
            aligned.append([label, 1])

    result: list[tuple[str, int]] = []
    for label, span in aligned:
        header = str(label)
        if header.upper().startswith("TGL"):
            continue
        result.append((header, int(span)))
    return result


def build_preview_html(
    data: InputData | None,
    records: list[ActivityRecord],
    template: TemplateDefinition | None = None,
) -> str:
    if not data or not records:
        return EMPTY_PREVIEW_HTML

    template = template or BUILTIN_TEMPLATE
    esc = _esc

    kop = "<br/>".join(
        f'<div style="text-align:center; font-size:14pt; font-weight:bold; color:#111827;">{esc(line)}</div>' for line in template.kop
    )
    kop_sub = "<br/>".join(
        f'<div style="text-align:center; font-size:9.5pt; color:#111827;">{esc(line)}</div>' for line in template.kop_sub
    )

    nomor = data["document_number"] or '<span style="color:#777777;">${nomor_naskah}</span>'

    signer_rows = _identity_table(
        [("Nama", data["signer_name"]), ("Jabatan", data["signer_position"])]
    )
    employee_rows = _identity_table(
        [
            ("Nama", data["employee_name"]),
            ("NIP", data["employee_nip"]),
            ("Pangkat/Golongan", f'{data["employee_rank"]}/{data["employee_group"]}'),
            ("Jabatan", data["employee_position"]),
        ]
    )

    # TGL header is rowspanned so it stays aligned with the day column in the
    # body rows; group cells are compressed to the selected category columns.
    group_cells = [
        '<th rowspan="2" style="color:#111827; border:1px solid #333333; background-color:#F5F5F5; padding:4px; vertical-align:middle; text-align:center;">TGL</th>'
    ]
    for header, span in _aligned_group_headers(template):
        if span == 1:
            group_cells.append(
                f'<th style="color:#111827; border:1px solid #333333; background-color:#F5F5F5; padding:4px; text-align:center;">{esc(header)}</th>'
            )
        else:
            group_cells.append(
                f'<th colspan="{span}" style="color:#111827; border:1px solid #333333; background-color:#F5F5F5; padding:4px; text-align:center;">{esc(header)}</th>'
            )
    group_row = "<tr>" + "".join(group_cells) + "</tr>"

    column_row = "<tr>" + "".join(
        f'<th style="color:#111827; border:1px solid #333333; background-color:#F5F5F5; padding:4px; text-align:center;">{esc(_category_header(column))}</th>' for column in template.categories
    ) + "</tr>"

    table_html = (
        f'<table border="1" cellspacing="0" cellpadding="4" width="100%" '
        f'style="font-size:9.5pt; border-collapse:collapse; color:#111827; border:1px solid #333333;">'
        f"{group_row}\n{column_row}\n{_table_rows_html(records, template)}\n{_totals_row_html(records, template)}"
        f"</table>"
    )

    return f"""<html>
<head>
<style>
    body {{
        background-color: #FFFFFF;
        color: #111827;
        font-family: '{template.font_family}', serif;
        font-size: 11pt;
        margin: 0;
        padding: 32px;
    }}
    p, div, td, th, span {{
        color: #111827;
    }}
</style>
</head>
<body>
{kop}
{kop_sub}
<div style="border-bottom-width:2px; border-bottom-style:solid; border-bottom-color:#000000; margin-top:6px; margin-bottom:14px;"></div>
<div style="text-align:center; font-size:13pt; font-weight:bold; margin-bottom:2px; color:#111827;">SURAT KETERANGAN</div>
<div style="text-align:center; margin-bottom:14px; color:#111827;">NOMOR. {nomor}</div>
<p style="color:#111827;">Yang bertanda tangan di bawah ini:</p>
{signer_rows}
<p style="margin-top:8px; color:#111827;">Dengan ini menerangkan bahwa:</p>
{employee_rows}
<p style="text-align:justify; margin-top:12px; color:#111827;">Telah melakukan kegiatan penyiapan pelayanan farmasi klinik dan pengelolaan perbekalan farmasi yang dilaksanakan di Instalasi Farmasi {esc(template.institution_name)} {esc(template.institution_region)} periode {esc(data["month"])} {esc(data["year"])} dengan rekapan data sebagai berikut:</p>
{table_html}
<p style="text-align:justify; margin-top:12px; color:#111827;">Demikian surat keterangan ini dibuat dengan sebenarnya untuk dapat dipergunakan sebagai data dukung SKP Triwulan {esc(QUARTER_ROMAN[data["quarter"]])} tahun {esc(data["year"])}.</p>
<div style="text-align:right; margin-top:18px; color:#111827;">
<div style="color:#111827;">{esc(template.signing_city)}, {esc(data["signing_date"])}</div>
<div style="margin-top:26px; color:#111827;">{esc(data["signer_position"])} {esc(template.institution_name)}</div>
<div style="margin-top:76px; color:#111827;">{esc(data["signer_name"])}</div>
<div style="color:#111827;">{esc(data["signer_rank"])}</div>
<div style="color:#111827;">NIP. {esc(data["signer_nip"])}</div>
</div>
</body></html>"""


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


class _GenerationWorker(QObject):
    """Runs a slow generation task (DOCX/PDF + LibreOffice) off the GUI thread."""

    finished = Signal(object)
    failed = Signal(str)

    def __init__(self, work: Callable[[], Path]) -> None:
        super().__init__()
        self._work = work

    def run(self) -> None:
        try:
            result = self._work()
            self.finished.emit(result)
        except Exception as error:  # noqa: BLE001 - surfaced to the UI
            self.failed.emit(str(error))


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
        self._worker_thread: QThread | None = None
        self._worker: _GenerationWorker | None = None
        self._generation_success: object | None = None
        self._failure_message: str = ""
        self._failure_detail: str = ""
        self._progress_dialog: QProgressDialog | None = None
        self._showing_pdf = False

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
        self.pdf_view.setMinimumHeight(340)
        self.preview_stack.addWidget(self.pdf_view)

        self.preview_stack.addWidget(self._create_content_preview_widget())

        group_layout.addWidget(self.preview_stack)

        return group_box

    def _create_status_label(self) -> QLabel:
        self.status_label = QLabel("Preview dokumen akan tersedia setelah proses generate.")
        self.status_label.setWordWrap(True)
        return self.status_label

    def _create_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.docx_button = QPushButton("Buat DOCX")
        self.pdf_button = QPushButton("Buat PDF")
        self.pdf_button.setObjectName("primary")
        self.open_button = QPushButton("Buka Dokumen")
        self.open_button.setEnabled(False)
        self.folder_button = QPushButton("Buka Folder")
        self.folder_button.setToolTip("Membuka folder tempat dokumen terakhir disimpan")
        self.folder_button.setEnabled(False)

        buttons_layout.addStretch()
        buttons_layout.addWidget(self.docx_button)
        buttons_layout.addWidget(self.pdf_button)
        buttons_layout.addWidget(self.open_button)
        buttons_layout.addWidget(self.folder_button)

        return buttons_layout

    def _connect_signals(self) -> None:
        self.docx_button.clicked.connect(self._on_generate_docx)
        self.pdf_button.clicked.connect(self._on_generate_pdf)
        self.open_button.clicked.connect(self._on_open_document)
        self.folder_button.clicked.connect(self._on_open_folder)

    def _create_content_preview_widget(self) -> QWidget:
        self.preview_browser = QTextBrowser()
        self.preview_browser.setOpenExternalLinks(False)
        self.preview_browser.setStyleSheet(
            "QTextBrowser { background-color: #FFFFFF; color: #111827; border: 1px solid #D0D5DD; border-radius: 6px; }"
        )
        self.preview_browser.setHtml(EMPTY_PREVIEW_HTML)
        return self.preview_browser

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
        template = self.report_state.template
        target = self._choose_save_path("Word Document (*.docx)", self.document_generator.output_filename(data, template))
        if target is None:
            return

        self._run_generation(
            work=lambda: self.document_generator.generate_docx(data, records, target, template),
            on_success=lambda result: self._finalize_docx(result),
            failure_message="Gagal membuat dokumen.",
            failure_detail="Gagal membuat dokumen.",
        )

    def _on_generate_pdf(self) -> None:
        if not self._validate_input():
            return

        data = self.report_state.input_data
        records = self.report_state.activity_records
        template = self.report_state.template
        suggested = self.document_generator.output_filename(data, template).replace(".docx", ".pdf")
        target = self._choose_save_path("PDF Document (*.pdf)", suggested)
        if target is None:
            return

        self._run_generation(
            work=lambda: self.document_generator.generate_pdf(data, records, target, template),
            on_success=lambda result: self._finalize_pdf(result),
            failure_message="Gagal membuat PDF (LibreOffice diperlukan); DOCX tetap tersimpan.",
            failure_detail="Gagal membuat PDF. DOCX mungkin tetap tersimpan.",
        )

    def _run_generation(
        self,
        work: Callable[[], Path],
        on_success: Callable[[Path], None],
        failure_message: str,
        failure_detail: str,
    ) -> None:
        """Run a generation task on a background thread and keep the UI
        responsive while LibreOffice/docx writes are in flight."""
        self._failure_message = failure_message
        self._failure_detail = failure_detail
        self._generation_success = on_success

        self._set_generating(True)
        self._worker_thread = QThread(self)
        self._worker = _GenerationWorker(work)
        self._worker.moveToThread(self._worker_thread)

        self._worker_thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_generation_finished)
        self._worker.failed.connect(self._on_generation_failed)
        self._worker.finished.connect(self._worker_thread.quit)
        self._worker.failed.connect(self._worker_thread.quit)
        self._worker_thread.finished.connect(self._worker.deleteLater)
        self._worker_thread.finished.connect(self._worker_thread.deleteLater)

        self._worker_thread.start()

    def _on_generation_finished(self, result: Path) -> None:
        self._set_generating(False)
        callback = self._generation_success
        self._generation_success = None
        callback(result)

    def _on_generation_failed(self, error: str) -> None:
        self._set_generating(False)
        self._generation_success = None
        self._show_content_preview()
        self.status_label.setText(self._failure_message)
        QMessageBox.critical(self, "Gagal Membuat Dokumen", f"{self._failure_detail}\n\n{error}")

    def _set_generating(self, generating: bool) -> None:
        self.docx_button.setEnabled(not generating)
        self.pdf_button.setEnabled(not generating)
        self.open_button.setEnabled(not generating and self._last_generated is not None)
        self.folder_button.setEnabled(not generating and self._last_generated is not None)

        if generating:
            self._progress_dialog = QProgressDialog("Membuat dokumen, mohon tunggu...", None, 0, 0, self)
            self._progress_dialog.setWindowModality(Qt.WindowModal)
            self._progress_dialog.setCancelButton(None)
            self._progress_dialog.setMinimumDuration(0)
            self._progress_dialog.show()
        else:
            if self._progress_dialog is not None:
                self._progress_dialog.close()
                self._progress_dialog.deleteLater()
                self._progress_dialog = None

    def is_generating(self) -> bool:
        thread = self._worker_thread
        if thread is None:
            return False
        try:
            return thread.isRunning()
        except RuntimeError:
            # The QThread was already garbage-collected after finishing.
            return False

    def _finalize_docx(self, result: Path) -> None:
        self._last_generated = result
        self.open_button.setEnabled(True)
        self.folder_button.setEnabled(True)
        self._show_content_preview()
        self.status_label.setText(f"DOCX tersimpan:\n{result}")
        QMessageBox.information(self, "Dokumen Berhasil Dibuat", f"Dokumen berhasil dibuat.\n\nLokasi:\n{result}")

    def _finalize_pdf(self, result: Path) -> None:
        self._last_generated = result
        self.open_button.setEnabled(True)
        self.folder_button.setEnabled(True)
        self._show_pdf_preview(result)
        self.status_label.setText(f"PDF tersimpan:\n{result}")
        QMessageBox.information(self, "Dokumen Berhasil Dibuat", f"Dokumen berhasil dibuat.\n\nLokasi:\n{result}")

    def _on_open_document(self) -> None:
        if self._last_generated is None or not self._last_generated.exists():
            self.open_button.setEnabled(False)
            return

        open_file_natively(self._last_generated)

    def _on_open_folder(self) -> None:
        if self._last_generated is None or not self._last_generated.exists():
            self.folder_button.setEnabled(False)
            return

        open_file_natively(self._last_generated.parent)

    def _show_pdf_preview(self, pdf_path: Path) -> None:
        self._pdf_document = QPdfDocument(self)
        self._pdf_document.statusChanged.connect(self._on_pdf_status_changed)
        self.pdf_view.setDocument(self._pdf_document)
        self._pdf_document.load(str(pdf_path))
        self._showing_pdf = True
        self.preview_stack.setCurrentWidget(self.pdf_view)

    def _on_pdf_status_changed(self, status: QPdfDocument.Status) -> None:
        if status == QPdfDocument.Status.Ready:
            self._showing_pdf = True
            self.preview_stack.setCurrentWidget(self.pdf_view)
        elif status == QPdfDocument.Status.Error:
            self._showing_pdf = False
            self._show_content_preview()

    def _show_content_preview(self) -> None:
        self._showing_pdf = False
        self._build_content_preview()
        self.preview_stack.setCurrentWidget(self.preview_browser)

    def _build_content_preview(self) -> None:
        self.preview_browser.setHtml(
            build_preview_html(
                self.report_state.input_data,
                self.report_state.activity_records,
                self.report_state.template,
            )
        )

    def refresh_preview(self) -> None:
        """Show the HTML content preview when navigating to this page, unless a
        real generated PDF is already on screen or still loading."""
        if self._showing_pdf:
            return
        self._build_content_preview()
        self.preview_stack.setCurrentWidget(self.preview_browser)
