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
from services.template_registry import BUILTIN_TEMPLATE, build_imported_definition, detect_template


def _data(output_folder: str) -> InputData:
    return {
        "month": "Juli",
        "year": 2026,
        "document_number": "",
        "output_folder": output_folder,
        "holidays": [Holiday(date=date(2026, 7, 17), name="Hari Raya")],
        "leaves": [Leave(date=date(2026, 7, 20), leave_type="Cuti")],
        "template_id": BUILTIN_TEMPLATE.id,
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
    keys = BUILTIN_TEMPLATE.category_keys()
    records = []
    for day in range(1, 32):
        records.append(
            ActivityRecord(
                date=date(2026, 7, day),
                day=day,
                counts={
                    keys[0]: day,
                    keys[1]: 1,
                    keys[2]: 2,
                    keys[3]: 3,
                    keys[4]: 4,
                    keys[5]: 0,
                },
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
    assert any("dr. Budi Santoso, M.Kes" in text for text in texts)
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

    expected_totals = SummaryCalculator().calculate(_records(), BUILTIN_TEMPLATE.category_keys())

    for offset, record in enumerate(_records()):
        row = table.rows[2 + offset]
        if DocumentGenerator._status_label(record):
            continue  # blocked rows show the status string instead
        for column in BUILTIN_TEMPLATE.categories:
            value = record.counts.get(column.key, 0)
            expected = str(value) if value else ""
            assert row.cells[column.column_index].text == expected

    total_row = table.rows[-1]
    for column in BUILTIN_TEMPLATE.categories:
        assert total_row.cells[column.column_index].text == str(expected_totals[column.key])


def test_generate_docx_renders_holiday_and_leave_status(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records())
    table = Document(output).tables[0]

    # Day 17 is flagged as a holiday -> "Hari Raya", day 20 as leave -> "Cuti".
    holiday_row = table.rows[2 + 16]
    assert any("Hari Raya" in cell.text for cell in holiday_row.cells)
    leave_row = table.rows[2 + 19]
    assert any("Cuti" in cell.text for cell in leave_row.cells)


def test_generate_docx_hides_zero_values(tmp_path):
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records())
    table = Document(output).tables[0]

    # A working day with all zero counts renders blank cells, not "0".
    all_zero = ActivityRecord(
        date=date(2026, 7, 10),
        day=10,
        counts={key: 0 for key in BUILTIN_TEMPLATE.category_keys()},
    )
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), [all_zero])
    table = Document(output).tables[0]
    row = table.rows[2]
    for column in BUILTIN_TEMPLATE.categories:
        assert row.cells[column.column_index].text == ""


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


def _build_short_imported_template(path: Path) -> None:
    """30 data rows, non-contiguous category columns (1, 3, 5), a TOTAL row,
    and a trailing footer row (so the TOTAL row is NOT the last row)."""
    document = Document()
    activity = document.add_table(rows=34, cols=6)

    activity.cell(0, 1).text = "JUMLAH KEGIATAN PENYIAPAN PELAYANAN FARMASI KLINIK"
    headers = ["TGL", "RESEP INDIVIDUAL", "KOLOM 2", "UDD", "KOLOM 4", "MONITORING SUHU DAN KELEMBAPAN"]
    for column_index, header in enumerate(headers):
        activity.cell(1, column_index).text = header

    for day in range(1, 31):
        activity.cell(1 + day, 0).text = str(day)
        for column_index in range(1, 6):
            activity.cell(1 + day, column_index).text = "0"

    activity.cell(32, 0).text = "TOTAL"
    activity.cell(33, 0).text = "SIGNATURE"

    document.save(str(path))


def _build_blank_date_template(path: Path) -> None:
    """Date column left blank (no pre-filled day numbers); 31 data rows."""
    document = Document()
    activity = document.add_table(rows=34, cols=3)
    for column_index, header in enumerate(["TGL", "RESEP INDIVIDUAL", "UDD"]):
        activity.cell(1, column_index).text = header
    for row_index in range(2, 33):
        activity.cell(row_index, 1).text = "0"
        activity.cell(row_index, 2).text = "0"
    activity.cell(33, 0).text = "TOTAL"
    document.save(str(path))


def _import_definition(path: Path, selected: list[tuple[int, str | None]]):
    detection = detect_template(path)
    return build_imported_definition(path, "Imported", detection, selected)


def test_generate_docx_with_short_imported_template(tmp_path):
    """A template with fewer data rows than the month must not crash, must fill
    up to its capacity, put totals on the real TOTAL row (not the footer), and
    render blocked rows even with non-contiguous category columns."""
    template_path = tmp_path / "short.docx"
    _build_short_imported_template(template_path)
    template = _import_definition(
        template_path,
        [(1, "resep_individual"), (3, "unit_dose_dispensing"), (5, "monitoring_suhu_kelembaban")],
    )
    assert template.data_row_count == 30
    assert template.total_row_is_last is False

    records = _records()  # 31 days; day 17 holiday, day 20 leave
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), records, template=template)
    table = Document(output).tables[template.table_index]

    # Days 1..30 filled (day number written to the date column).
    assert table.rows[2].cells[0].text == "1"
    assert table.rows[2 + 29].cells[0].text == "30"
    # Day 31 is beyond the template's capacity -> left blank, no crash.
    assert table.rows[32].cells[0].text == "TOTAL"
    # Footer row untouched.
    assert table.rows[33].cells[0].text == "SIGNATURE"

    # Blocked row (day 17) rendered without crashing on non-contiguous columns.
    assert any("Hari Raya" in cell.text for cell in table.rows[2 + 16].cells)

    # Totals land on the TOTAL row (index 32), matching the calculator.
    expected_totals = SummaryCalculator().calculate(records, template.category_keys())
    total_row = table.rows[32]
    for column in template.categories:
        assert total_row.cells[column.column_index].text == str(expected_totals[column.key])


def test_generate_docx_with_blank_date_column_imported_template(tmp_path):
    """Day numbers are written into the template's date column when it ships
    blank."""
    template_path = tmp_path / "blank_date.docx"
    _build_blank_date_template(template_path)
    template = _import_definition(
        template_path,
        [(1, "resep_individual"), (2, "unit_dose_dispensing")],
    )

    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), _records(), template=template)
    table = Document(output).tables[template.table_index]

    assert table.rows[2].cells[0].text == "1"
    assert table.rows[2 + 16].cells[0].text == "17"
    assert table.rows[2 + 30].cells[0].text == "31"
    assert table.rows[33].cells[0].text == "TOTAL"


def test_generate_docx_trims_unused_rows_for_short_month(tmp_path):
    """A 28-day month must produce a table with exactly 28 data rows instead
    of leaving three blank date rows before TOTAL."""
    records = _records()[:28]
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), records)
    table = Document(output).tables[0]

    assert len(table.rows) == 2 + 28 + 1
    assert table.rows[2 + 27].cells[0].text == "28"
    assert table.rows[-1].cells[0].text == "TOTAL"


def test_generate_docx_trims_unused_rows_with_footer_below_total(tmp_path):
    template_path = tmp_path / "short.docx"
    _build_short_imported_template(template_path)
    template = _import_definition(
        template_path,
        [(1, "resep_individual"), (3, "unit_dose_dispensing"), (5, "monitoring_suhu_kelembaban")],
    )

    records = _records()[:28]
    output = DocumentGenerator().generate_docx(_data(str(tmp_path)), records, template=template)
    table = Document(output).tables[template.table_index]

    assert len(table.rows) == 2 + 28 + 1 + 1
    assert table.rows[2 + 27].cells[0].text == "28"
    assert table.rows[30].cells[0].text == "TOTAL"
    assert table.rows[31].cells[0].text == "SIGNATURE"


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
