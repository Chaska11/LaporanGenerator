from datetime import date
from pathlib import Path
import time

from PySide6.QtWidgets import QApplication

from models.activity_record import ActivityRecord
from models.input_data import InputData
from services.app_settings_repository import AppSettingsRepository
from services.document_generator import DocumentGenerator
from services.template_registry import BUILTIN_TEMPLATE
from ui.pages.preview_page import PreviewPage
from utils.report_state import ReportState


def _make_state() -> ReportState:
    state = ReportState()
    state.input_data = InputData(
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
    state.activity_records = [ActivityRecord(date=date(2026, 7, day), day=day) for day in range(1, 32)]
    return state


def _make_page(monkeypatch) -> PreviewPage:
    monkeypatch.setattr("ui.pages.preview_page.QMessageBox.information", lambda *args, **kwargs: None)
    monkeypatch.setattr("ui.pages.preview_page.QMessageBox.critical", lambda *args, **kwargs: None)
    monkeypatch.setattr("ui.pages.preview_page.QMessageBox.warning", lambda *args, **kwargs: None)
    return PreviewPage(_make_state(), DocumentGenerator(), AppSettingsRepository())


def _patch_dialog(monkeypatch, path: str) -> None:
    monkeypatch.setattr(
        "ui.pages.preview_page.QFileDialog.getSaveFileName",
        lambda *args, **kwargs: (path, ""),
    )


def _pump_until(qapp: QApplication, condition, timeout: float = 10.0) -> None:
    """Pump the Qt event loop until a condition holds (generation runs on a
    worker thread). Also drains events so the worker QThread is fully torn
    down before test teardown."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        qapp.processEvents()
        if condition():
            break
        time.sleep(0.01)
    qapp.processEvents()


def _thread_finished(page: PreviewPage) -> bool:
    thread = page._worker_thread
    if thread is None:
        return True
    try:
        return not thread.isRunning()
    except RuntimeError:
        return True


def _wait_generation(page: PreviewPage, qapp: QApplication, condition) -> None:
    _pump_until(qapp, lambda: condition() and _thread_finished(page))


def test_requires_input_data(qapp, db, monkeypatch):
    monkeypatch.setattr("ui.pages.preview_page.QMessageBox.warning", lambda *args, **kwargs: None)
    page = PreviewPage(ReportState(), DocumentGenerator(), AppSettingsRepository())
    _patch_dialog(monkeypatch, "/tmp/x.docx")
    page._on_generate_docx()
    assert not Path("/tmp/x.docx").exists()


def test_page_is_idle_after_creation(qapp, db, monkeypatch):
    page = _make_page(monkeypatch)
    assert page.is_generating() is False


def test_generate_docx_uses_dialog_and_saves(qapp, db, monkeypatch, tmp_path):
    target = tmp_path / "Laporan_Kegiatan_Farmasi_2026_07.docx"
    _patch_dialog(monkeypatch, str(target))
    page = _make_page(monkeypatch)

    page._on_generate_docx()

    _wait_generation(page, qapp, lambda: target.exists())

    assert target.exists()
    assert "Laporan_Kegiatan_Farmasi_2026_07.docx" in page.status_label.text()
    assert page.preview_stack.currentIndex() == 1  # content fallback
    preview_html = page.preview_browser.toHtml()
    assert "SURAT KETERANGAN" in preview_html
    assert "dr. Budi Santoso" in preview_html
    assert "Siti Aminah" in preview_html
    assert "TOTAL" in preview_html
    assert "1" in page.preview_browser.toPlainText()  # first activity day rendered


def test_generate_docx_cancel_does_nothing(qapp, db, monkeypatch, tmp_path):
    target = tmp_path / "x.docx"
    _patch_dialog(monkeypatch, "")
    page = _make_page(monkeypatch)
    page._on_generate_docx()
    assert not target.exists()


def test_generate_pdf_failure_shows_fallback(qapp, db, monkeypatch):
    _patch_dialog(monkeypatch, "/tmp/x.pdf")
    page = _make_page(monkeypatch)

    def fail(*args, **kwargs):
        raise RuntimeError("converter missing")

    monkeypatch.setattr(page.document_generator, "generate_pdf", fail)

    page._on_generate_pdf()
    _wait_generation(page, qapp, lambda: "DOCX tetap tersimpan" in page.status_label.text())
    assert page.preview_stack.currentIndex() == 1
    assert "DOCX tetap tersimpan" in page.status_label.text()


def test_generate_pdf_success_shows_real_preview(qapp, db, monkeypatch, tmp_path):
    pdf_file = tmp_path / "Laporan_Kegiatan_Farmasi_2026_07.pdf"
    pdf_file.write_bytes(
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]>>endobj\n"
        b"trailer<</Size 3/Root 1 0 R>>\n%%EOF\n"
    )
    _patch_dialog(monkeypatch, str(pdf_file))
    page = _make_page(monkeypatch)

    def fake_generate_pdf(data, records, output_path=None, template=None):
        return Path(output_path)

    monkeypatch.setattr(page.document_generator, "generate_pdf", fake_generate_pdf)

    page._on_generate_pdf()
    _wait_generation(page, qapp, lambda: page.preview_stack.currentIndex() == 0)
    assert page.preview_stack.currentIndex() == 0  # QPdfView
    assert "Laporan_Kegiatan_Farmasi_2026_07.pdf" in page.status_label.text()

def test_folder_button_enabled_after_generation(qapp, db, monkeypatch, tmp_path):
    page = _make_page(monkeypatch)
    target = tmp_path / "dokumen.docx"
    target.write_text("x")

    assert not page.folder_button.isEnabled()
    page._finalize_docx(target)

    assert page.folder_button.isEnabled()
    assert page.open_button.isEnabled()
    assert page._last_generated == target
