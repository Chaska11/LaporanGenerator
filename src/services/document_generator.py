import re
from pathlib import Path

from docx import Document
from docx.document import Document as DocxDocument
from docx.table import Table
from docx.text.paragraph import Paragraph
from docx.text.run import Run

from models.activity_record import ActivityRecord
from models.input_data import InputData
from services.activity_planner import ActivityPlanner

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

PLACEHOLDER_PATTERN = re.compile(r"\$\{(\w+)\}")

# Row/column layout constants for the activity table. Named so future
# columns (day name, activity, etc.) can be added without guessing indices.
HEADER_ROW_COUNT = 1
DATE_COLUMN_INDEX = 0
DAY_COLUMN_INDEX = 1
ACTIVITY_COLUMN_INDEX = 2


class DocumentGenerator:
    def __init__(self) -> None:
        self.activity_planner = ActivityPlanner()

    def generate_docx(self, data: InputData) -> Path:
        activity_records = self.activity_planner.build(data)
        print(f"Generated {len(activity_records)} dates")
        total_days = len(activity_records)

        filename = self._generate_output_filename(data)
        output_path = Path(data["output_folder"]) / filename

        document = Document(TEMPLATE_PATH)

        self._replace_placeholders(document, data)

        activity_table = self._get_activity_table(document)
        print("Activity table loaded")

        self._add_activity_rows(activity_table, total_days)
        self._fill_activity_dates(activity_table, activity_records)
        self._fill_activity_days(activity_table, activity_records)
        self._fill_activity_names(activity_table, activity_records)

        document.save(output_path)
        print(f"Document saved to: {output_path}")

        return output_path

    def generate_pdf(self, data: InputData) -> None:
        print(data)

    def _generate_output_filename(self, data: InputData) -> str:
        month_number = MONTHS.index(data["month"]) + 1
        return f"Laporan_Kegiatan_Farmasi_{data['year']}_{month_number:02d}.docx"

    def _get_activity_table(self, document: DocxDocument) -> Table:
        # Only one report template exists today, so there is no ambiguity in
        # picking the first table. Revisit if multiple templates are added.
        if not document.tables:
            raise ValueError("Tidak ditemukan tabel pada template.")

        return document.tables[0]

    def _add_activity_rows(self, activity_table: Table, total_days: int) -> None:
        # The template ships with one pre-formatted empty data row, which is
        # reused as-is to preserve its styling instead of being recreated.
        existing_data_rows = len(activity_table.rows) - HEADER_ROW_COUNT
        rows_to_add = total_days - existing_data_rows

        for _ in range(rows_to_add):
            activity_table.add_row()

    def _fill_activity_dates(self, activity_table: Table, activity_records: list[ActivityRecord]) -> None:
        # Only the date column is filled here; other columns (day name,
        # activity, etc.) belong to later sprints and must stay untouched.
        first_data_row_index = HEADER_ROW_COUNT

        for offset, record in enumerate(activity_records):
            row = activity_table.rows[first_data_row_index + offset]
            row.cells[DATE_COLUMN_INDEX].text = str(record.day)

    def _fill_activity_days(self, activity_table: Table, activity_records: list[ActivityRecord]) -> None:
        # The day name is already resolved on the ActivityRecord, so no
        # calendar logic is needed here.
        first_data_row_index = HEADER_ROW_COUNT

        for offset, record in enumerate(activity_records):
            row = activity_table.rows[first_data_row_index + offset]
            row.cells[DAY_COLUMN_INDEX].text = record.day_name

    def _fill_activity_names(self, activity_table: Table, activity_records: list[ActivityRecord]) -> None:
        # record.activity is still empty at this stage, so the DOCX output
        # is unchanged until a future sprint populates it.
        first_data_row_index = HEADER_ROW_COUNT

        for offset, record in enumerate(activity_records):
            row = activity_table.rows[first_data_row_index + offset]
            row.cells[ACTIVITY_COLUMN_INDEX].text = record.activity

    def _replace_placeholders(self, document: DocxDocument, data: InputData) -> None:
        placeholder_data = self._build_placeholder_data(data)
        self._replace_paragraphs(document.paragraphs, placeholder_data)
        self._replace_tables(document.tables, placeholder_data)

    def _build_placeholder_data(self, data: InputData) -> dict[str, str]:
        # Both key sets are provided because the template's placeholder
        # names don't match InputData's field names.
        return {
            "month": str(data["month"]),
            "year": str(data["year"]),
            "document_number": str(data["document_number"]),
            "signer": str(data["signer"]),
            "bulan": str(data["month"]),
            "tahun": str(data["year"]),
            "nomor_naskah": str(data["document_number"]),
            "nama_pegawai": str(data["signer"]),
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