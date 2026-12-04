"""Render a compact, real preview image of a template's activity table.

The thumbnail is built from the template's own .docx so column widths,
merged header cells, fonts, and borders match the document the user will
actually generate. Only the table header plus a few data rows are kept, which
is the part that distinguishes one template from another.
"""

import logging
import shutil
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Cm
from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtPdf import QPdfDocument

from services.libreoffice import convert_to_pdf
from services.template_registry import BUILTIN_TEMPLATES, TemplateDefinition
from utils.resources import resource_path

log = logging.getLogger(__name__)

SAMPLE_ROWS = 4
RENDER_SCALE = 2.5
MAX_THUMBNAIL_WIDTH = 900
BUILTIN_THUMBNAIL_DIR = "src/resources/template_thumbs"


def _is_builtin(template: TemplateDefinition) -> bool:
    return template.id in {builtin.id for builtin in BUILTIN_TEMPLATES}


def thumbnail_path(template: TemplateDefinition) -> Path:
    """Where the thumbnail for ``template`` lives.

    Built-in templates ship pre-rendered PNGs with the app. Imported and
    duplicated templates keep a sidecar PNG next to their stored .docx.
    """
    if _is_builtin(template):
        return resource_path(f"{BUILTIN_THUMBNAIL_DIR}/{template.id}.png")
    return Path(template.template_path).with_suffix(".png")


def _set_cell_text(cell, text: str) -> None:
    paragraph = cell.paragraphs[0]
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in paragraph.runs[1:]:
            run.text = ""
    else:
        paragraph.add_run(text)


def _clear_story(story) -> None:
    element = story._element
    for child in list(element.iterchildren()):
        if child.tag.endswith("}p") or child.tag.endswith("}tbl"):
            element.remove(child)


def _prepare_page(document) -> None:
    section = document.sections[0]
    width, height = section.page_width, section.page_height
    if width is None or height is None:
        width, height = Cm(21.0), Cm(29.7)
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width, section.page_height = max(width, height), min(width, height)
    section.left_margin = Cm(0.5)
    section.right_margin = Cm(0.5)
    section.top_margin = Cm(0.5)
    section.bottom_margin = Cm(0.5)
    section.header_distance = Cm(0)
    section.footer_distance = Cm(0)
    # The letterhead/signature lives in the body for these templates, but
    # clear any header/footer parts too so they never leak into the crop.
    section.different_first_page_header_footer = False
    for story in (section.header, section.footer):
        _clear_story(story)


def build_thumbnail_docx(template: TemplateDefinition, output_path: Path, rows: int = SAMPLE_ROWS) -> Path:
    """Create a temporary .docx containing only the activity table.

    ``rows`` data rows are kept below the header; the rest (including the
    TOTAL row) are removed so the image stays compact.
    """
    document = Document(str(template.template_path))
    if len(document.tables) <= template.table_index:
        raise ValueError("Template tidak memiliki tabel kegiatan.")

    activity_table = document.tables[template.table_index]

    body = document.element.body
    table_element = activity_table._tbl
    for child in list(body.iterchildren()):
        if child is table_element or child.tag.endswith("}sectPr"):
            continue
        body.remove(child)

    _prepare_page(document)

    header_rows = max(template.header_row_count, 0)
    keep = header_rows + max(rows, 0)
    for row in list(activity_table.rows)[keep:]:
        row._tr.getparent().remove(row._tr)

    available = max(len(activity_table.rows) - header_rows, 0)
    for offset in range(min(rows, available)):
        row = activity_table.rows[header_rows + offset]
        date_cell = row.cells[template.date_column_index]
        if not date_cell.text.strip():
            _set_cell_text(date_cell, str(offset + 1))

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    document.save(str(output_path))
    return output_path


def _flatten_on_white(image: QImage) -> QImage:
    """QPdfDocument renders a transparent background; composite it on white."""
    if image.isNull():
        return image
    flattened = QImage(image.size(), QImage.Format_RGB32)
    flattened.fill(Qt.white)
    painter = QPainter(flattened)
    painter.drawImage(0, 0, image)
    painter.end()
    return flattened


def _crop_whitespace(image: QImage, padding: int = 12) -> QImage:
    """Trim the white page margins around the rendered table."""
    if image.isNull():
        return image

    sample = image
    if sample.width() > 500:
        sample = sample.scaled(500, 500, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    sample = sample.convertToFormat(QImage.Format_RGB32)

    min_x, min_y = sample.width(), sample.height()
    max_x, max_y = -1, -1
    for y in range(sample.height()):
        for x in range(sample.width()):
            color = sample.pixelColor(x, y)
            if color.red() < 245 or color.green() < 245 or color.blue() < 245:
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)

    if max_x < min_x or max_y < min_y:
        return image

    scale_x = image.width() / sample.width()
    scale_y = image.height() / sample.height()
    left = max(0, int(min_x * scale_x) - padding)
    top = max(0, int(min_y * scale_y) - padding)
    right = min(image.width(), int((max_x + 1) * scale_x) + padding)
    bottom = min(image.height(), int((max_y + 1) * scale_y) + padding)

    return image.copy(QRect(left, top, max(1, right - left), max(1, bottom - top)))


def _render_pdf_first_page(pdf_path: Path, output_path: Path, scale: float = RENDER_SCALE) -> None:
    document = QPdfDocument()
    try:
        document.load(str(pdf_path))
        if document.pageCount() < 1:
            raise RuntimeError("PDF thumbnail tidak memiliki halaman.")

        point_size = document.pagePointSize(0)
        render_size = QSize(
            max(1, int(point_size.width() * scale)),
            max(1, int(point_size.height() * scale)),
        )
        image = document.render(0, render_size)
        if image.isNull():
            raise RuntimeError("Gagal merender halaman PDF menjadi gambar.")

        image = _crop_whitespace(_flatten_on_white(image))
        if image.width() > MAX_THUMBNAIL_WIDTH:
            image = image.scaledToWidth(MAX_THUMBNAIL_WIDTH, Qt.SmoothTransformation)

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if not image.save(str(output_path), "PNG"):
            raise RuntimeError(f"Gagal menyimpan thumbnail ke {output_path}.")
    finally:
        document.close()


def generate_thumbnail(
    template: TemplateDefinition,
    settings=None,
    output_path: Path | None = None,
    rows: int = SAMPLE_ROWS,
) -> Path:
    """Render ``template``'s activity table to ``output_path`` (PNG)."""
    output_path = Path(output_path) if output_path else thumbnail_path(template)

    with tempfile.TemporaryDirectory(prefix="laporan_thumb_") as temp_dir:
        temp_dir_path = Path(temp_dir)
        docx_path = temp_dir_path / "thumbnail.docx"
        pdf_path = temp_dir_path / "thumbnail.pdf"

        build_thumbnail_docx(template, docx_path, rows=rows)
        if not convert_to_pdf(docx_path, pdf_path, settings):
            raise RuntimeError("LibreOffice tidak tersedia atau gagal mengonversi thumbnail.")

        _render_pdf_first_page(pdf_path, output_path)

    return output_path


def ensure_thumbnail(
    template: TemplateDefinition,
    settings=None,
    rows: int = SAMPLE_ROWS,
    force: bool = False,
) -> Path | None:
    """Return an existing thumbnail, generating it when possible.

    Failures are logged and reported as ``None`` so a missing LibreOffice
    never blocks the Dashboard.
    """
    path = thumbnail_path(template)
    if path.exists() and not force:
        return path

    # A frozen build keeps bundled assets read-only; built-in thumbnails must
    # be generated at build time by tools/generate_template_thumbnails.py.
    if _is_builtin(template) and getattr(sys, "frozen", False):
        return path if path.exists() else None

    try:
        return generate_thumbnail(template, settings=settings, output_path=path, rows=rows)
    except Exception:  # noqa: BLE001 - thumbnails are a progressive enhancement
        log.warning("Gagal membuat thumbnail template %s", template.id, exc_info=True)
        return None


def copy_thumbnail(source: TemplateDefinition, target: TemplateDefinition) -> bool:
    """Copy an existing thumbnail when duplicating a template."""
    source_path = thumbnail_path(source)
    target_path = thumbnail_path(target)
    if source_path == target_path or not source_path.exists():
        return False
    try:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, target_path)
        return True
    except OSError:
        log.warning("Gagal menyalin thumbnail %s -> %s", source_path, target_path, exc_info=True)
        return False


def remove_thumbnail(template: TemplateDefinition) -> None:
    """Delete a generated sidecar thumbnail (built-in assets are never removed)."""
    if _is_builtin(template):
        return
    path = thumbnail_path(template)
    try:
        if path.exists():
            path.unlink()
    except OSError:
        log.debug("Gagal menghapus thumbnail %s", path, exc_info=True)
