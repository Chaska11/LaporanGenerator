import logging
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.document import Document as DocxDocument
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from models.activity_record import ActivityRecord
from models.input_data import InputData
from services.summary_calculator import SummaryCalculator
from utils.constants import CATEGORY_COLUMNS, MONTHS, QUARTER_ROMAN

log = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATE_PATH = PROJECT_ROOT / "templates" / "laporan_kegiatan_farmasi.docx"

PLACEHOLDER_PATTERN = re.compile(r"\$\{(\w+)\}")

# Row/column layout constants for the activity table.
# The real template has 2 header rows (a merged group-title row, then the
# actual column-name row), 31 pre-built data rows (TGL already filled
# 1..31), and one TOTAL row at the end. There is no "day name" column and
# no free-text "activity" column — instead there are 5 numeric category
# columns.
HEADER_ROW_COUNT = 2


class DocumentGenerator:
    def __init__(self) -> None:
        self.summary_calculator = SummaryCalculator()

    def generate_docx(
        self,
        data: InputData,
        activity_records: list[ActivityRecord],
        output_path: Path | None = None,
    ) -> Path:
        log.info("Generated %s dates", len(activity_records))

        if output_path is None:
            filename = self.output_filename(data)
            output_path = Path(data["output_folder"]) / filename
        else:
            output_path = Path(output_path)

        document = Document(TEMPLATE_PATH)

        self._replace_placeholders(document, data)

        activity_table = self._get_activity_table(document)
        log.info("Activity table loaded")

        self._fill_activity_counts(activity_table, activity_records)

        document.save(output_path)
        log.info("Document saved to: %s", output_path)

        return output_path

    def generate_pdf(
        self,
        data: InputData,
        activity_records: list[ActivityRecord],
        output_path: Path | None = None,
    ) -> Path:
        if output_path is None:
            filename = self.output_filename(data)
            docx_path = Path(data["output_folder"]) / filename
            pdf_path = docx_path.with_suffix(".pdf")
        else:
            output_path = Path(output_path)
            docx_path = output_path.with_suffix(".docx")
            pdf_path = output_path

        self.generate_docx(data, activity_records, docx_path)
        return self._convert_to_pdf(docx_path, pdf_path)

    def preview_pdf(
        self,
        data: InputData,
        activity_records: list[ActivityRecord],
    ) -> Path:
        """Generate a PDF into a temp folder purely for on-screen preview,
        so the user's chosen output folder is not cluttered with extra files."""
        temp_dir = Path(tempfile.mkdtemp(prefix="laporan_preview_"))
        docx_path = self.generate_docx(data, activity_records, temp_dir / self.output_filename(data))
        return self._convert_to_pdf(docx_path, temp_dir / self.output_filename(data).replace(".docx", ".pdf"))

    def _convert_to_pdf(self, docx_path: Path, pdf_path: Path | None = None) -> Path:
        if pdf_path is None:
            pdf_path = docx_path.with_suffix(".pdf")

        if self._convert_with_libreoffice(docx_path, pdf_path):
            log.info("PDF saved to: %s (via LibreOffice)", pdf_path)
            return pdf_path

        raise RuntimeError(
            "Gagal membuat PDF: LibreOffice tidak ditemukan/berhasil "
            "digunakan di komputer ini. Instal LibreOffice untuk mengaktifkan "
            "fitur Generate PDF.\n\n"
            "Microsoft Word tidak lagi dipakai untuk konversi PDF karena "
            "otomatisasi AppleScript memicu prompt izin keamanan macOS."
        )

    def _convert_with_libreoffice(self, docx_path: Path, pdf_path: Path) -> bool:
        candidates = ["soffice"]
        if sys.platform == "darwin":
            candidates.append("/Applications/LibreOffice.app/Contents/MacOS/soffice")

        for command in candidates:
            try:
                result = subprocess.run(
                    [
                        command,
                        "--headless",
                        "--convert-to",
                        "pdf",
                        "--outdir",
                        str(docx_path.parent),
                        str(docx_path),
                    ],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
            except FileNotFoundError:
                continue
            except subprocess.TimeoutExpired:
                continue

            return result.returncode == 0 and pdf_path.exists()

        return False

    def output_filename(self, data: InputData) -> str:
        month_number = MONTHS.index(data["month"]) + 1
        return f"Laporan_Kegiatan_Farmasi_{data['year']}_{month_number:02d}.docx"

    def _get_activity_table(self, document: DocxDocument) -> Table:
        # Only one report template exists today, so there is no ambiguity in
        # picking the first table. Revisit if multiple templates are added.
        if not document.tables:
            raise ValueError("Tidak ditemukan tabel pada template.")

        return document.tables[0]

    def _fill_activity_counts(self, activity_table: Table, activity_records: list[ActivityRecord]) -> None:
        # The template always ships 31 pre-built data rows (for the longest
        # possible month) plus a TOTAL row at the end, regardless of the
        # actual month length. Rows beyond len(activity_records) (e.g. day
        # 29-31 in a shorter month) are simply left blank, and the TOTAL
        # row is always the table's last row.
        first_data_row_index = HEADER_ROW_COUNT

        for offset, record in enumerate(activity_records):
            row = activity_table.rows[first_data_row_index + offset]

            status = self._status_label(record)
            if status:
                # Merge all category cells so the status spans the row.
                merged_cell = row.cells[1]
                for column_index in list(CATEGORY_COLUMNS)[1:]:
                    merged_cell = merged_cell.merge(row.cells[column_index])
                self._set_cell_text(merged_cell, status)
            else:
                for column_index, field_name in CATEGORY_COLUMNS.items():
                    value = getattr(record, field_name)
                    text = str(value) if value else ""
                    self._set_cell_text(row.cells[column_index], text)

        totals = self.summary_calculator.calculate(activity_records)
        total_row = activity_table.rows[-1]
        for column_index, field_name in CATEGORY_COLUMNS.items():
            self._set_cell_text(total_row.cells[column_index], str(totals[field_name]))

        # Normalize every cell (TGL column, data, status labels, TOTAL row,
        # headers) to centered alignment, horizontally and vertically.
        self._center_all_cells(activity_table)

    @staticmethod
    def _status_label(record: ActivityRecord) -> str:
        """Official status string for a blocked (holiday/leave) row, or ""."""
        if record.leave_type:
            return "CUTI BERSAMA"
        if record.holiday_name:
            return "LIBUR"
        return ""

    @staticmethod
    def _set_cell_text(cell, text: str) -> None:
        # Reuse the cell's first paragraph + first run so the template's
        # centering/font formatting is preserved.
        paragraph = cell.paragraphs[0]
        if paragraph.runs:
            paragraph.runs[0].text = text
            for run in paragraph.runs[1:]:
                run.text = ""
        else:
            paragraph.add_run(text)

    @staticmethod
    def _center_all_cells(table: Table) -> None:
        for row in table.rows:
            seen = set()
            for cell in row.cells:
                tc = cell._tc
                if id(tc) in seen:
                    continue  # merged cell already processed
                seen.add(id(tc))
                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                try:
                    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                except Exception:
                    pass

    def _replace_placeholders(self, document: DocxDocument, data: InputData) -> None:
        placeholder_data = self._build_placeholder_data(data)
        self._replace_paragraphs(document.paragraphs, placeholder_data)
        self._replace_tables(document.tables, placeholder_data)

    def _build_placeholder_data(self, data: InputData) -> dict[str, str]:
        # Template placeholder names (Indonesian) differ from InputData's
        # field names, and there are two distinct people involved: the
        # signer (pejabat penandatangan) and the employee being reported on.
        return {
            "bulan": str(data["month"]),
            "tahun": str(data["year"]),
            "triwulan": QUARTER_ROMAN[data["quarter"]],
            "tanggal_ttd": str(data["signing_date"]),
            # Signatory name is preserved exactly as entered (titles such as
            # "dr.", "M.Gizi", "Ph.D." must keep their original casing).
            "nama_penandatangan": str(data["signer_name"]),
            "jabatan_penandatangan": str(data["signer_position"]),
            "pangkat_penandatangan": str(data["signer_rank"]),
            "nip_penandatangan": str(data["signer_nip"]),
            "nama_pegawai": str(data["employee_name"]),
            "nip_pegawai": str(data["employee_nip"]),
            "pangkat_pegawai": str(data["employee_rank"]),
            "golongan_pegawai": str(data["employee_group"]),
            "jabatan_pegawai": str(data["employee_position"]),
            # nomor_naskah and ttd_pengirim are intentionally NOT included
            # here, so the placeholder engine leaves them as raw
            # ${nomor_naskah} / ${ttd_pengirim} text. SRIKANDI detects
            # these placeholders to assign the document number and apply
            # the digital signature.
        }

    def _replace_paragraphs(self, paragraphs: list[Paragraph], placeholder_data: dict[str, str]) -> None:
        for paragraph in paragraphs:
            self._replace_in_paragraph(paragraph, placeholder_data)

    def _replace_tables(self, tables: list[Table], placeholder_data: dict[str, str]) -> None:
        for table in tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_in_paragraph(paragraph, placeholder_data)

    def _replace_in_paragraph(self, paragraph: Paragraph, placeholder_data: dict[str, str]) -> None:
        # Word may split one placeholder across multiple runs, so matching
        # must happen on the combined text rather than run-by-run.
        full_text = "".join(run.text for run in paragraph.runs)
        match = PLACEHOLDER_PATTERN.search(full_text)

        while match:
            key = match.group(1)

            if key in placeholder_data:
                value = placeholder_data[key]
                self._replace_span_in_runs(paragraph.runs, match.start(), match.end(), value)
                full_text = "".join(run.text for run in paragraph.runs)
                match = PLACEHOLDER_PATTERN.search(full_text)
            else:
                # Skip past unknown placeholders instead of leaving `match`
                # unchanged, which would loop forever on the same position.
                match = PLACEHOLDER_PATTERN.search(full_text, match.end())

    def _replace_span_in_runs(self, runs: list[Run], start: int, end: int, value: str) -> None:
        # The first overlapping run keeps its formatting and receives the
        # replacement value; later overlapping runs only lose the
        # placeholder portion, so no formatting is lost or duplicated.
        position = 0
        is_first_overlap = True

        for run in runs:
            run_start = position
            run_end = position + len(run.text)
            position = run_end

            if run_start >= end or run_end <= start:
                continue

            overlap_start = max(start, run_start)
            overlap_end = min(end, run_end)
            before = run.text[: overlap_start - run_start]
            after = run.text[overlap_end - run_start :]

            if is_first_overlap:
                run.text = before + value + after
                is_first_overlap = False
            else:
                run.text = before + after
