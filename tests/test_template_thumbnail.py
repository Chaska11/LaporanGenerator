from pathlib import Path

import pytest
from docx import Document
from PySide6.QtGui import QImage

from services import template_thumbnail
from services.libreoffice import available as libreoffice_available
from services.template_registry import BUILTIN_TEMPLATE, TemplateDefinition
from utils.resources import resource_path


def _imported(tmp_path: Path, name: str = "uji") -> TemplateDefinition:
    docx_path = tmp_path / f"{name}.docx"
    Document().save(str(docx_path))
    return TemplateDefinition(
        id=f"imported_{name}",
        name=f"Template {name}",
        template_path=docx_path,
        output_prefix=name,
    )


def test_thumbnail_path_builtin_uses_bundled_asset():
    path = template_thumbnail.thumbnail_path(BUILTIN_TEMPLATE)
    assert path == resource_path(f"src/resources/template_thumbs/{BUILTIN_TEMPLATE.id}.png")
    assert path.exists()


def test_thumbnail_path_imported_is_sidecar(tmp_path):
    definition = _imported(tmp_path)
    assert template_thumbnail.thumbnail_path(definition) == tmp_path / "uji.png"


def test_build_thumbnail_docx_keeps_header_and_four_rows(tmp_path):
    output = tmp_path / "thumb.docx"
    template_thumbnail.build_thumbnail_docx(BUILTIN_TEMPLATE, output, rows=4)

    document = Document(str(output))
    assert len(document.tables) == 1
    table = document.tables[0]
    assert len(table.rows) == BUILTIN_TEMPLATE.header_row_count + 4
    assert table.rows[0].cells[0].text.strip() == "TGL"
    assert [table.rows[index].cells[0].text.strip() for index in range(2, 6)] == ["1", "2", "3", "4"]


def test_ensure_thumbnail_returns_existing_without_generating(tmp_path, monkeypatch):
    definition = _imported(tmp_path)
    sidecar = template_thumbnail.thumbnail_path(definition)
    sidecar.write_bytes(b"existing")

    monkeypatch.setattr(
        template_thumbnail,
        "generate_thumbnail",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("should not generate")),
    )

    assert template_thumbnail.ensure_thumbnail(definition) == sidecar


def test_ensure_thumbnail_returns_none_when_generation_fails(tmp_path, monkeypatch):
    definition = _imported(tmp_path)

    def fail(*args, **kwargs):
        raise RuntimeError("libreoffice missing")

    monkeypatch.setattr(template_thumbnail, "generate_thumbnail", fail)
    assert template_thumbnail.ensure_thumbnail(definition) is None


def test_copy_and_remove_thumbnail(tmp_path):
    source = _imported(tmp_path, "sumber")
    target = _imported(tmp_path, "salinan")
    source_png = template_thumbnail.thumbnail_path(source)
    source_png.write_bytes(b"png-bytes")

    assert template_thumbnail.copy_thumbnail(source, target) is True
    assert template_thumbnail.thumbnail_path(target).read_bytes() == b"png-bytes"

    template_thumbnail.remove_thumbnail(target)
    assert not template_thumbnail.thumbnail_path(target).exists()
    assert source_png.exists()


def test_remove_thumbnail_never_deletes_builtin_asset():
    asset = template_thumbnail.thumbnail_path(BUILTIN_TEMPLATE)
    template_thumbnail.remove_thumbnail(BUILTIN_TEMPLATE)
    assert asset.exists()


@pytest.mark.skipif(not libreoffice_available(), reason="LibreOffice tidak terpasang")
def test_generate_thumbnail_renders_real_png(qapp, tmp_path):
    output = tmp_path / "real.png"
    result = template_thumbnail.generate_thumbnail(BUILTIN_TEMPLATE, output_path=output)

    assert result == output
    image = QImage(str(output))
    assert not image.isNull()
    assert image.width() > 100
    assert image.height() > 40
