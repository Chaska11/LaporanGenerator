from pathlib import Path

from docx import Document
from docx.document import Document as DocxDocument
from docx.table import Table
from docx.text.paragraph import Paragraph

from models.input_data import InputData
from services.activity_date_engine import ActivityDateEngine

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATE_PATH = PROJECT_ROOT / "templates" / "laporan_kegiatan_farmasi.docx"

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


class DocumentGenerator:
    def __init__(self) -> None:
        self.activity_date_engine = ActivityDateEngine()

    def generate_docx(self, data: InputData) -> Path:
        activity_dates = self.activity_date_engine.generate_dates(data["month"], data["year"])
        print(f"Generated {len(activity_dates)} dates")
        total_days = len(activity_dates)

        filename = self._generate_output_filename(data)
        output_path = Path(data["output_folder"]) / filename

        document = Document(TEMPLATE_PATH)

        self._replace_placeholders(document, data)

        activity_table = self._get_activity_table(document)
        print("Activity table loaded")

        self._add_activity_rows(activity_table, total_days)

        document.save(output_path)
        print(f"Document saved to: {output_path}")

        return output_path

    def generate_pdf(self, data: InputData) -> None:
        print(data)

    def _generate_output_filename(self, data: InputData) -> str:
        month_number = MONTHS.index(data["month"]) + 1
        return f"Laporan_Kegiatan_Farmasi_{data['year']}_{month_number:02d}.docx"

    def _get_activity_table(self, document: DocxDocument) -> Table:
        # Only one activity-report template exists today, so the first table
        # is used directly. This can be revisited if multiple templates with
        # different table layouts are introduced later.
        if not document.tables:
            raise ValueError("Tidak ditemukan tabel pada template.")

        return document.tables[0]

    def _add_activity_rows(self, activity_table: Table, total_days: int) -> None:
        # The template already has one header row plus one empty data row.
        # That existing data row is reused as the first row; additional rows
        # are appended only for the remaining dates.
        existing_data_rows = len(activity_table.rows) - 1
        rows_to_add = total_days - existing_data_rows

        for _ in range(rows_to_add):
            activity_table.add_row()

    def _replace_placeholders(self, document: DocxDocument, data: InputData) -> None:
        self._replace_paragraphs(document.paragraphs, data)
        self._replace_tables(document.tables, data)

    def _replace_paragraphs(self, paragraphs: list[Paragraph], data: InputData) -> None:
        for paragraph in paragraphs:
            self._replace_in_paragraph(paragraph, data)

    def _replace_tables(self, tables: list[Table], data: InputData) -> None:
        for table in tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_in_paragraph(paragraph, data)

    def _replace_in_paragraph(self, paragraph: Paragraph, data: InputData) -> None:
        for key, value in data.items():
            placeholder = f"${{{key}}}"
            self._replace_placeholder_in_runs(paragraph.runs, placeholder, str(value))

    def _replace_placeholder_in_runs(self, runs: list, placeholder: str, value: str) -> None:
        # Placeholder may be split across several runs (e.g. "${" / "bulan" / "}").
        # We repeatedly locate the placeholder in the combined run text and patch
        # only the runs it overlaps, so runs outside the placeholder keep their
        # original formatting untouched.
        full_text = "".join(run.text for run in runs)

        while placeholder in full_text:
            start = full_text.index(placeholder)
            end = start + len(placeholder)
            self._replace_span_in_runs(runs, start, end, value)
            full_text = "".join(run.text for run in runs)

    def _replace_span_in_runs(self, runs: list, start: int, end: int, value: str) -> None:
        # Replace the text range [start, end) of the combined run text with
        # `value`. The first overlapping run receives the replacement value
        # (keeping its formatting); other overlapping runs only keep the
        # portions of their text that fall outside the range.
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