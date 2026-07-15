from pathlib import Path

from docx import Document
from docx.document import Document as DocxDocument
from docx.table import Table
from docx.text.paragraph import Paragraph

from models.input_data import InputData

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
    def generate_docx(self, data: InputData) -> Path:
        filename = self._generate_output_filename(data)
        output_path = Path(data["output_folder"]) / filename

        document = Document(TEMPLATE_PATH)
        self._replace_placeholders(document, data)
        document.save(output_path)
        print(f"Document saved to: {output_path}")

        return output_path

    def generate_pdf(self, data: InputData) -> None:
        print(data)

    def _generate_output_filename(self, data: InputData) -> str:
        month_number = MONTHS.index(data["month"]) + 1
        return f"Laporan_Kegiatan_Farmasi_{data['year']}_{month_number:02d}.docx"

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
        for run in paragraph.runs:
            for key, value in data.items():
                placeholder = f"{{{{{key}}}}}"
                if placeholder in run.text:
                    run.text = run.text.replace(placeholder, str(value))