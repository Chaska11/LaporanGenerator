import os
from datetime import date
from pathlib import Path

import pytest
from docx import Document

from models.activity_record import ActivityRecord
from models.holiday import Holiday
from models.input_data import InputData
from models.leave import Leave
from services.document_generator import DocumentGenerator
from services.summary_calculator import SummaryCalculator
from utils.constants import CATEGORY_COLUMNS


def _data(output_folder: str) -> InputData:
    return {
        "month": "Juli",
        "year": 2026,
        "document_number": "",
        "output_folder": output_folder,
        "holidays": [Holiday(date=date(2026, 7, 17), name="Hari Raya")],
        "leaves": [Leave(date=date(2026, 7, 20), leave_type="Cuti")],
        "signer_name": "dr. Budi Santoso, M.Kes",
        "signer_position": "Kepala Instalasi Farmasi",
        "signer_rank": "Pembina Tk. I",
        "signer_nip": "197001011999031001",
        "employee_name": "Siti Aminah, S.Farm., Apt.",
        "employee_nip": "198505052010012001",
        "employee_rank": "Penata Muda",
        "employee_group": "III/a",
        "employee_position": "Apoteker Ahli Pertama",
        "quarter": 3,
        "signing_date": "31 Juli 2026",
    }


def _records() -> list[ActivityRecord]:
    records = []
    for day in range(1, 32):
        records.append(
            ActivityRecord(
                date=date(2026, 7, day),
                day=day,
                resep_individual=day,
                unit_dose_dispensing=1,
                menerima_menyimpan_perbekalan=2,
                cek_stok_narkotika_oot=3,
                monitoring_trolly_emergency=4,
                monitoring_suhu_kelembaban=0,
            )
        )
    records[16].holiday_name = "Hari Raya"
    records[19].leave_type = "Cuti"
    return records


def _all_paragraphs(document: Document) -> list[str]:
    texts = [p.text for p in document.paragraphs]
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                texts.extend(p.text for p in cell.paragraphs)
    return texts


def test_generate_output_filename():
    filename = DocumentGenerator().output_filename(_data("/tmp"))
    assert filename == "Laporan_Kegiatan_Farmasi_2026_07.docx"


def test_generate_docx_to_explicit_path(tmp_path):
    target = tmp_path / "custom_name.docx"
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records(), target)
    assert output == target
    assert target.exists()


def test_generate_docx_writes_file_and_replaces_placeholders(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records())
    assert output == tmp_path / "Laporan_Kegiatan_Farmasi_2026_07.docx"
    assert output.exists()

    document = Document(output)
    texts = _all_paragraphs(document)

    assert any("31 Juli 2026" in text for text in texts)
    assert any("DR. BUDI SANTOSO, M.KES" in text for text in texts)
    assert any("Siti Aminah, S.Farm., Apt." in text for text in texts)
    assert any("Triwulan III" in text for text in texts)


def test_generate_docx_keeps_srikandi_placeholders(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records())
    texts = _all_paragraphs(Document(output))

    assert any("${nomor_naskah}" in text for text in texts)
    assert any("${ttd_pengirim}" in text for text in texts)


def test_generate_docx_fills_table_and_totals(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records())
    table = Document(output).tables[0]

    expected_totals = SummaryCalculator().calculate(_records())

    for offset, record in enumerate(_records()):
        row = table.rows[2 + offset]
        if DocumentGenerator._status_label(record):
            continue  # blocked rows show the status string instead
        for column_index, field_name in CATEGORY_COLUMNS.items():
            value = getattr(record, field_name)
            expected = str(value) if value else ""
            assert row.cells[column_index].text == expected

    total_row = table.rows[-1]
    for column_index, field_name in CATEGORY_COLUMNS.items():
        assert total_row.cells[column_index].text == str(expected_totals[field_name])


def test_generate_docx_renders_holiday_and_leave_status(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records())
    table = Document(output).tables[0]

    # Day 17 is flagged as a holiday -> "LIBUR", day 20 as leave -> "CUTI BERSAMA".
    holiday_row = table.rows[2 + 16]
    assert any("LIBUR" in cell.text for cell in holiday_row.cells)
    leave_row = table.rows[2 + 19]
    assert any("CUTI BERSAMA" in cell.text for cell in leave_row.cells)


def test_generate_docx_hides_zero_values(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records())
    table = Document(output).tables[0]

    # A working day with all zero counts renders blank cells, not "0".
    all_zero = ActivityRecord(
        date=date(2026, 7, 10),
        day=10,
        resep_individual=0,
        unit_dose_dispensing=0,
        menerima_menyimpan_perbekalan=0,
        cek_stok_narkotika_oot=0,
        monitoring_trolly_emergency=0,
        monitoring_suhu_kelembaban=0,
    )
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), [all_zero])
    table = Document(output).tables[0]
    row = table.rows[2]
    for column_index, field_name in CATEGORY_COLUMNS.items():
        assert row.cells[column_index].text == ""


def test_replace_placeholder_split_across_runs():
    document = Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("Semarang, ${tanggal")
    paragraph.add_run("_ttd}")

    DocumentGenerator()._replace_in_paragraph(paragraph, {"tanggal_ttd": "31 Juli 2026"})

    assert paragraph.text == "Semarang, 31 Juli 2026"


def test_replace_unknown_placeholder_is_ignored():
    document = Document()
    paragraph = document.add_paragraph()
    paragraph.add_run("X ${unknown} Y")

    DocumentGenerator()._replace_in_paragraph(paragraph, {})

    assert paragraph.text == "X ${unknown} Y"


def test_generate_docx_empty_records(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), [])
    assert output.exists()


# PDF conversion drives Microsoft Word/LibreOffice, which is slow and
# environment-dependent, so these tests only run when explicitly enabled.
pytestmark_pdf = pytest.mark.skipif(
    os.environ.get("RUN_PDF_TESTS") != "1",
    reason="Set RUN_PDF_TESTS=1 untuk menjalankan test PDF.",
)


@pytestmark_pdf
def test_generate_pdf_to_explicit_path(tmp_path):
    target = tmp_path / "custom.pdf"
    output = DocumentGenerator().generate_pdf(_data(str(tmp_path)), _records(), target)
    assert output == target
    assert target.exists()


@pytestmark_pdf
def test_preview_pdf_returns_existing_pdf(tmp_path):
    pdf_path = DocumentGenerator().preview_pdf(_data(str(tmp_path)), _records())
    assert pdf_path.exists()
    assert pdf_path.suffix == ".pdf"
