from pathlib import Path

from docx import Document

from models.input_data import InputData

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATE_PATH = PROJECT_ROOT / "templates" / "laporan_kegiatan_farmasi.docx"
OUTPUT_FILENAME = "test_output.docx"


class DocumentGenerator:
    def generate_docx(self, data: InputData) -> None:
        output_path = Path(data["output_folder"]) / OUTPUT_FILENAME

        document = Document(TEMPLATE_PATH)
        document.save(output_path)
        print(f"Document saved to: {output_path}")

    def generate_pdf(self, data: InputData) -> None:
        print(data)