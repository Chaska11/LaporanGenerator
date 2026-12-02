import logging
import os
import re
import subprocess
import sys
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
from services.template_registry import BUILTIN_TEMPLATE, TemplateDefinition
from utils.constants import MONTHS, QUARTER_ROMAN

log = logging.getLogger(__name__)

PLACEHOLDER_PATTERN = re.compile(r"\$\{(\w+)\}")


class DocumentGenerator:
    def __init__(self, app_settings_repository=None) -> None:
        self.summary_calculator = SummaryCalculator()
        self.app_settings_repository = app_settings_repository

    def generate_docx(
        self,
        data: InputData,
        activity_records: list[ActivityRecord],
        output_path: Path | None = None,
        template: TemplateDefinition | None = None,
    ) -> Path:
        template = template or BUILTIN_TEMPLATE
        log.info("Generated %s dates", len(activity_records))

        if output_path is None:
            filename = self.output_filename(data, template)
            output_path = Path(data["output_folder"]) / filename
        else:
            output_path = Path(output_path)

        document = Document(str(template.template_path))

        self._replace_placeholders(document, data)

        activity_table = self._get_activity_table(document, template)
        log.info("Activity table loaded")

        self._fill_activity_counts(activity_table, activity_records, template)

        document.save(output_path)
        log.info("Document saved to: %s", output_path)

        return output_path

    def generate_pdf(
        self,
        data: InputData,
        activity_records: list[ActivityRecord],
        output_path: Path | None = None,
        template: TemplateDefinition | None = None,
    ) -> Path:
        template = template or BUILTIN_TEMPLATE
        if output_path is None:
            filename = self.output_filename(data, template)
            docx_path = Path(data["output_folder"]) / filename
            pdf_path = docx_path.with_suffix(".pdf")
        else:
            output_path = Path(output_path)
            docx_path = output_path.with_suffix(".docx")
            pdf_path = output_path

        self.generate_docx(data, activity_records, docx_path, template)
        return self._convert_to_pdf(docx_path, pdf_path)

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
        elif os.name == "nt":
            candidates += [
                r"C:\Program Files\LibreOffice\program\soffice.exe",
                r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
            ]

        # User override from Settings always wins (non-default installs,
        # portable LibreOffice, non-standard install drives).
        configured = self.app_settings_repository.get_libreoffice_path() if self.app_settings_repository else ""
        if configured.strip():
            candidates.insert(0, configured.strip())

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
                log.warning("Konversi PDF via %s melewati batas waktu 60 detik.", command)
                continue

            return result.returncode == 0 and pdf_path.exists()

        return False

    def output_filename(self, data: InputData, template: TemplateDefinition | None = None) -> str:
        template = template or BUILTIN_TEMPLATE
        month_number = MONTHS.index(data["month"]) + 1
        return f"{template.output_prefix}_{data['year']}_{month_number:02d}.docx"

    def _get_activity_table(self, document: DocxDocument, template: TemplateDefinition) -> Table:
        if len(document.tables) <= template.table_index:
            raise ValueError("Tidak ditemukan tabel pada template.")

        return document.tables[template.table_index]

    def _fill_activity_counts(
        self,
        activity_table: Table,
        activity_records: list[ActivityRecord],
        template: TemplateDefinition,
    ) -> None:
        if not template.categories:
            raise ValueError("Template tidak memiliki kolom kategori kegiatan.")

        # The template ships pre-built data rows (for the longest possible
        # month) plus a TOTAL row. Rows beyond the template's own capacity
        # (data_row_count) are left blank instead of crashing, and the TOTAL
        # row is located via total_row_is_last so it never lands on a
        # trailing footer/signature row.
        category_columns = [column.column_index for column in template.categories]
        first_data_row_index = template.header_row_count
        data_row_count = max(template.data_row_count, 0)
        fillable = min(len(activity_records), data_row_count) if data_row_count else len(activity_records)

        if fillable < len(activity_records):
            log.warning(
                "Template hanya memuat %s baris data, melebihi %s hari bulan ini; "
                "baris setelah hari ke-%s dibiarkan kosong.",
                data_row_count,
                len(activity_records),
                fillable,
            )

        # Short months (e.g. February) must not leave empty date rows behind
        # in the generated table, so unused data rows before TOTAL are removed.
        removed_rows = 0
        if data_row_count:
            total_index = self._total_row_index(activity_table, template)
            removed_rows = self._trim_unused_data_rows(
                activity_table,
                first_data_row_index + fillable,
                total_index,
            )

        for offset in range(fillable):
            record = activity_records[offset]
            row = activity_table.rows[first_data_row_index + offset]

            # Day number goes into the template's date column, so imported
            # templates with a blank date column still render the calendar.
            self._set_cell_text(row.cells[template.date_column_index], str(record.day))

            status = self._status_label(record)
            if status:
                # Merge all category cells so the status spans the row.
                # Only possible when the columns are contiguous (the built-in
                # template is); otherwise write into the first cell only.
                if self._is_contiguous(category_columns):
                    merged_cell = row.cells[category_columns[0]]
                    for column_index in category_columns[1:]:
                        merged_cell = merged_cell.merge(row.cells[column_index])
                    self._set_cell_text(merged_cell, status)
                else:
                    self._set_cell_text(row.cells[category_columns[0]], status)
            else:
                for column in template.categories:
                    value = record.counts.get(column.key, 0)
                    text = str(value) if value else ""
                    self._set_cell_text(row.cells[column.column_index], text)

        totals = self.summary_calculator.calculate(activity_records, template.category_keys())
        if data_row_count:
            total_row = activity_table.rows[total_index - removed_rows]
        else:
            total_row = self._find_total_row(activity_table, template)
        for column in template.categories:
            self._set_cell_text(total_row.cells[column.column_index], str(totals[column.key]))

        # Normalize every cell (TGL column, data, status labels, TOTAL row,
        # headers) to centered alignment, horizontally and vertically.
        self._center_all_cells(activity_table)

    @staticmethod
    def _total_row_index(activity_table: Table, template: TemplateDefinition) -> int:
        if template.total_row_is_last:
            return len(activity_table.rows) - 1
        return min(
            template.header_row_count + template.data_row_count,
            len(activity_table.rows) - 1,
        )

    @staticmethod
    def _trim_unused_data_rows(activity_table: Table, start_index: int, total_index: int) -> int:
        """Remove blank data rows between the last real date and TOTAL.

        Returns how many rows were removed so the caller can adjust the TOTAL
        row index. Deleting from the bottom keeps the remaining indices valid.
        """
        removed = 0
        for row_index in range(total_index - 1, start_index - 1, -1):
            row = activity_table.rows[row_index]
            row._tr.getparent().remove(row._tr)
            removed += 1
        return removed

    @staticmethod
    def _is_contiguous(column_indices: list[int]) -> bool:
        if not column_indices:
            return False
        return column_indices[-1] - column_indices[0] == len(column_indices) - 1

    @staticmethod
    def _find_total_row(activity_table: Table, template: TemplateDefinition) -> Table:
        """Locate the TOTAL row. When total_row_is_last is False the row sits
        right after the data region (e.g. a footer follows it)."""
        if not template.total_row_is_last:
            total_index = template.header_row_count + template.data_row_count
            if 0 <= total_index < len(activity_table.rows):
                return activity_table.rows[total_index]
        return activity_table.rows[-1]

    @staticmethod
    def _status_label(record: ActivityRecord) -> str:
        """Official status string for a blocked (holiday/leave) row, or ""."""
        if record.leave_type:
            return record.leave_type
        if record.holiday_name:
            return record.holiday_name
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
                except Exception as error:  # noqa: BLE001 - cosmetic only
                    log.debug("Tidak dapat mengatur perataan vertikal sel: %s", error)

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
