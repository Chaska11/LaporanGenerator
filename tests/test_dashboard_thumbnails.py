from pathlib import Path

from docx import Document
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QPixmap
from PySide6.QtWidgets import QLabel, QMessageBox

from services.template_registry import (
    BUILTIN_TEMPLATE,
    BUILTIN_TEMPLATES,
    build_imported_definition,
    detect_template,
)
from services.template_thumbnail import thumbnail_path
from ui.main_window import MainWindow
from ui.pages.dashboard_page import TemplateCard, _ThumbnailLabel


def _synthetic_template(path: Path) -> None:
    document = Document()
    activity = document.add_table(rows=5, cols=3)
    activity.cell(0, 0).text = "TGL"
    activity.cell(0, 1).text = "RESEP INDIVIDUAL"
    activity.cell(0, 2).text = "UDD"
    activity.cell(1, 0).text = "TGL"
    activity.cell(1, 1).text = "RESEP INDIVIDUAL"
    activity.cell(1, 2).text = "UDD"
    activity.cell(2, 0).text = "1"
    activity.cell(3, 0).text = "2"
    activity.cell(4, 0).text = "TOTAL"
    document.save(str(path))


def _register_imported(window: MainWindow, tmp_path: Path):
    path = tmp_path / "template_uji.docx"
    _synthetic_template(path)
    detection = detect_template(path)
    selected = [(column.column_index, column.key) for column in detection.columns]
    definition = build_imported_definition(path, "Template Uji", detection, selected)
    window.template_registry.save_imported(definition)
    window.dashboard_page.refresh_summary()
    return definition


def test_builtin_cards_render_thumbnail_images(qapp, db):
    window = MainWindow()
    window.dashboard_page.refresh_summary()

    cards = window.dashboard_page._cards_container._cards()
    assert len(cards) == len(BUILTIN_TEMPLATES)
    for card in cards:
        assert card.findChild(_ThumbnailLabel) is not None


def test_card_without_thumbnail_shows_hint(qapp, db):
    card = TemplateCard(
        BUILTIN_TEMPLATE,
        active=False,
        thumbnail=None,
        thumbnail_hint="Pratinjau tabel perlu LibreOffice.",
    )

    texts = [label.text() for label in card.findChildren(QLabel)]
    assert "Pratinjau tabel perlu LibreOffice." in texts


def test_card_double_click_requests_preview(qapp, db):
    card = TemplateCard(BUILTIN_TEMPLATE, active=False)
    emitted: list[str] = []
    card.preview_requested.connect(emitted.append)

    event = QMouseEvent(
        QEvent.MouseButtonDblClick,
        QPointF(5, 5),
        QPointF(5, 5),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier,
    )
    card.mouseDoubleClickEvent(event)

    assert emitted == [BUILTIN_TEMPLATE.id]


def test_selecting_template_updates_cards_without_rebuilding(qapp, db):
    window = MainWindow()
    window.dashboard_page.refresh_summary()
    first_card = window.dashboard_page._cards_container._cards()[0]
    target = next(template for template in BUILTIN_TEMPLATES if template.id != first_card.template_id)

    window.dashboard_page._on_template_changed(target.id)

    cards = window.dashboard_page._cards_container._cards()
    assert first_card in cards
    assert first_card._active is False


def test_open_preview_opens_dialog_for_existing_thumbnail(qapp, db, monkeypatch):
    window = MainWindow()
    opened: list[tuple[str, Path]] = []

    class FakeDialog:
        def __init__(self, template, thumbnail, parent=None):
            opened.append((template.id, thumbnail))

        def exec(self):
            return 0

    monkeypatch.setattr("ui.pages.dashboard_page.TemplatePreviewDialog", FakeDialog)
    window.dashboard_page._open_template_preview(BUILTIN_TEMPLATE.id)

    assert opened
    assert opened[0][0] == BUILTIN_TEMPLATE.id
    assert opened[0][1].exists()


def test_dashboard_generates_missing_imported_thumbnail(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    definition = _register_imported(window, tmp_path)
    sidecar = thumbnail_path(definition)
    if sidecar.exists():
        sidecar.unlink()

    created: list[str] = []

    def fake_ensure(template, settings=None, **kwargs):
        path = thumbnail_path(template)
        path.write_bytes(b"png")
        created.append(template.id)
        return path

    monkeypatch.setattr("ui.pages.dashboard_page.ensure_thumbnail", fake_ensure)
    monkeypatch.setattr("ui.pages.dashboard_page.libreoffice_available", lambda settings=None: True)
    monkeypatch.setattr(window.dashboard_page, "isVisible", lambda: True)

    window.dashboard_page._ensure_missing_thumbnails()

    assert definition.id in created
    assert sidecar.exists()


def test_imported_template_generates_thumbnail_after_import(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    definition = _register_imported(window, tmp_path)
    called: list[str] = []

    monkeypatch.setattr(
        "ui.main_window.ensure_thumbnail",
        lambda template, settings=None: called.append(template.id),
    )
    window._generate_imported_thumbnail(definition)

    assert called == [definition.id]


def test_builtin_template_does_not_generate_thumbnail_after_import(qapp, db, monkeypatch):
    window = MainWindow()
    called: list[str] = []

    monkeypatch.setattr(
        "ui.main_window.ensure_thumbnail",
        lambda template, settings=None: called.append(template.id),
    )
    window._generate_imported_thumbnail(BUILTIN_TEMPLATE)

    assert called == []


def test_delete_template_removes_thumbnail_sidecar(qapp, db, tmp_path, monkeypatch):
    window = MainWindow()
    definition = _register_imported(window, tmp_path)
    sidecar = thumbnail_path(definition)
    sidecar.write_bytes(b"png")

    monkeypatch.setattr(
        "ui.main_window.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.Yes,
    )
    window._delete_template(definition.id)

    assert not sidecar.exists()
    assert window.template_registry.get(definition.id) is None

def test_preview_dialog_fits_wide_thumbnail_without_cropping(qapp, db, tmp_path):
    from ui.pages.dashboard_page import TemplatePreviewDialog

    image_path = tmp_path / "thumb_wide.png"
    pixmap = QPixmap(900, 285)
    pixmap.fill(Qt.white)
    assert pixmap.save(str(image_path))

    dialog = TemplatePreviewDialog(BUILTIN_TEMPLATE, image_path)
    dialog.show()
    qapp.processEvents()

    label = dialog.image_label
    shown = label.pixmap()
    assert not shown.isNull()
    assert shown.width() <= label.width()
    assert shown.height() <= label.height()

    screen = dialog.screen()
    if screen is not None:
        available = screen.availableGeometry()
        assert dialog.width() <= available.width()
        assert dialog.height() <= available.height()

    dialog.close()
