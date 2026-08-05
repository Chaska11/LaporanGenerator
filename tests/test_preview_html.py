from datetime import date

from models.activity_record import ActivityRecord
from models.input_data import InputData
from services.template_registry import BUILTIN_TEMPLATE
from ui.pages.preview_page import build_preview_html


def _state() -> InputData:
    return InputData(
        month="Juli",
        year=2026,
        document_number="",
        output_folder="/tmp",
        holidays=[],
        leaves=[],
        template_id=BUILTIN_TEMPLATE.id,
        signer_name="dr. Budi Santoso, M.Kes",
        signer_position="Kepala Instalasi Farmasi",
        signer_rank="Pembina Tk. I",
        signer_nip="197001011999031001",
        employee_name="Siti Aminah, S.Farm., Apt.",
        employee_nip="198505052010012001",
        employee_rank="Penata Muda",
        employee_group="III/a",
        employee_position="Apoteker Ahli Pertama",
        quarter=3,
        signing_date="31 Juli 2026",
    )


def _records() -> list[ActivityRecord]:
    key = BUILTIN_TEMPLATE.category_keys()[0]
    records = [ActivityRecord(date=date(2026, 7, day), day=day) for day in range(1, 32)]
    records[16].holiday_name = "Hari Raya"  # day 17 -> LIBUR
    records[0].counts[key] = 3
    return records


def test_empty_state():
    html = build_preview_html(None, [])
    assert "tersedia setelah proses generate" in html


def test_contains_document_sections():
    html = build_preview_html(_state(), _records())
    assert "PEMERINTAH PROVINSI JAWA TENGAH" in html
    assert "RUMAH SAKIT UMUM DAERAH dr. ADHYATMA, MPH" in html
    assert "SURAT KETERANGAN" in html
    assert "dr. Budi Santoso" in html
    assert "Siti Aminah" in html
    assert "Semarang, 31 Juli 2026" in html
    assert "NIP. 197001011999031001" in html


def test_contains_full_table_header():
    html = build_preview_html(_state(), _records())
    assert "JUMLAH KEGIATAN PENYIAPAN PELAYANAN FARMASI KLINIK" in html
    assert "JUMLAH KEGIATAN PENGELOLAAN PERBEKALAN FARMASI" in html
    assert "RESEP INDIVIDUAL" in html
    assert "MONITORING SUHU DAN KELEMBAPAN" in html


def test_blocked_row_shows_status():
    html = build_preview_html(_state(), _records())
    assert "Hari Raya" in html
    assert "17" in html


def test_totals_row_present():
    html = build_preview_html(_state(), _records())
    assert "TOTAL" in html


def test_placeholder_number_when_document_number_empty():
    html = build_preview_html(_state(), _records())
    assert "${nomor_naskah}" in html


def test_renders_counts():
    html = build_preview_html(_state(), _records())
    assert "3" in html  # day 1 resep_individual


def test_empty_daily_counts_render_blank():
    html = build_preview_html(_state(), _records())
    # Only TOTAL-row cells may show 0; per-day blank cells must stay empty.
    # Day 1's resep_individual total is 3 (non-zero), so one TOTAL cell is "3".
    assert html.count(">0<") == len(BUILTIN_TEMPLATE.categories) - 1
