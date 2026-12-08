from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QDialogButtonBox,
    QFrame,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from services.app_settings_repository import AppSettingsRepository
from services.employee_repository import EmployeeRepository
from services.holiday_repository import HolidayRepository
from services.leave_repository import LeaveRepository
from services.libreoffice import available as libreoffice_available
from services.signer_repository import SignerRepository
from services.template_registry import (
    BUILTIN_TEMPLATES,
    CATEGORY_CATALOG,
    TemplateDefinition,
    TemplateRegistry,
)
from services.template_thumbnail import ensure_thumbnail, thumbnail_path
from ui.widgets.page_header import PageHeader

WORKFLOW_STEPS = (
    "1. Atur data master (Pegawai, Penandatangan) dan template di halaman Pengaturan.",
    "2. Isi libur/cuti serta data laporan untuk bulan terpilih di halaman Data Laporan.",
    "3. Isi jumlah kegiatan harian di halaman Aktivitas.",
    "4. Tinjau lalu buat dokumen DOCX/PDF di halaman Pratinjau.",
)

THUMBNAIL_HEIGHT = 110
THUMBNAIL_HINT_WITHOUT_LIBREOFFICE = "Pratinjau tabel perlu LibreOffice."
THUMBNAIL_HINT_GENERIC = "Pratinjau tabel belum tersedia."


def _category_label(column) -> str:
    if column.label:
        return column.label
    info = CATEGORY_CATALOG.get(column.key)
    return info.label if info else "Kolom"


def _is_builtin(template: TemplateDefinition) -> bool:
    return template.id in {builtin.id for builtin in BUILTIN_TEMPLATES}


class _ThumbnailLabel(QLabel):
    """QLabel that keeps the source image crisp while scaling to fit."""

    def __init__(self, pixmap: QPixmap, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._source = pixmap
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumHeight(THUMBNAIL_HEIGHT - 12)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def _refresh(self) -> None:
        if self._source.isNull():
            return
        self.setPixmap(
            self._source.scaled(
                max(1, self.width()),
                max(1, self.height()),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._refresh()


class TemplatePreviewDialog(QDialog):
    """Large preview of the template's activity table."""

    def __init__(
        self,
        template: TemplateDefinition,
        thumbnail: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"Pratinjau Template — {template.name}")
        self.setMinimumSize(560, 260)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 12)
        layout.setSpacing(10)

        title = QLabel(template.name)
        title.setStyleSheet("font-size:15px; font-weight:700; color:#22303F;")
        layout.addWidget(title)

        pixmap = QPixmap(str(thumbnail))
        screen = self.screen()
        available = screen.availableGeometry() if screen is not None else None
        if available is not None:
            max_width = min(int(available.width() * 0.82), 1160)
            max_height = min(int(available.height() * 0.80), 780)
        else:
            max_width, max_height = 900, 500

        # Reserve space for the title, optional description, buttons and margins.
        chrome_height = 150
        image_box_height = max(120, max_height - chrome_height)
        if pixmap.isNull():
            target_width, target_height = 560, 200
        else:
            scale = min(max_width / pixmap.width(), image_box_height / pixmap.height())
            target_width = max(1, int(pixmap.width() * scale))
            target_height = max(1, int(pixmap.height() * scale))

        if pixmap.isNull():
            image = QLabel("Pratinjau tidak tersedia.")
        else:
            # A self-scaling label keeps the wide table thumbnail inside the
            # dialog at every window size instead of cropping it.
            image = _ThumbnailLabel(pixmap)
        image.setAlignment(Qt.AlignCenter)
        image.setMinimumHeight(120)
        image.setStyleSheet("background:#FFFFFF; border:1px solid #E2E6EA; border-radius:8px;")
        self.image_label = image
        layout.addWidget(image, 1)

        if template.description:
            description = QLabel(template.description)
            description.setWordWrap(True)
            description.setProperty("role", "hint")
            layout.addWidget(description)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        layout.addWidget(buttons)

        width = target_width + 48
        height = target_height + chrome_height
        if available is not None:
            width = min(width, available.width() - 48)
            height = min(height, available.height() - 48)
        self.resize(max(width, self.minimumWidth()), max(height, self.minimumHeight()))


class TemplateCard(QFrame):
    """A clickable template card showing a real table preview when available."""

    selected = Signal(str)
    preview_requested = Signal(str)

    def __init__(
        self,
        template: TemplateDefinition,
        active: bool,
        thumbnail: Path | None = None,
        thumbnail_hint: str = "",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._template_id = template.id
        self._active = active
        self.setObjectName("templateCardActive" if active else "templateCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumSize(250, 200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        title_row = QHBoxLayout()
        title_label = QLabel(template.name)
        title_label.setWordWrap(True)
        title_label.setStyleSheet("font-size:14px; font-weight:700; color:#22303F; border:none; background:transparent;")
        title_row.addWidget(title_label, 1)

        self._badge = QLabel("AKTIF")
        self._badge.setStyleSheet(
            "background:#EE6C4D; color:#FFFFFF; border:none; border-radius:8px; "
            "padding:2px 8px; font-size:9px; font-weight:700;"
        )
        self._badge.setVisible(active)
        title_row.addWidget(self._badge, 0, Qt.AlignTop)
        layout.addLayout(title_row)

        double_click_hint = QLabel("Klik 2× untuk memperbesar")
        double_click_hint.setStyleSheet("font-size:10px; color:#7A8794; border:none; background:transparent;")
        layout.addWidget(double_click_hint)

        if thumbnail is not None:
            layout.addWidget(self._build_thumbnail(thumbnail), 1)
        else:
            layout.addWidget(self._build_preview(template), 1)
            hint = QLabel(thumbnail_hint or THUMBNAIL_HINT_GENERIC)
            hint.setWordWrap(True)
            hint.setStyleSheet("font-size:10.5px; color:#7A8794; border:none; background:transparent;")
            layout.addWidget(hint)

        kind = "Bawaan" if _is_builtin(template) else "Impor"
        meta = QLabel(f"{kind} · {len(template.categories)} kolom")
        meta.setStyleSheet("font-size:10.5px; color:#7A8794; border:none; background:transparent;")
        layout.addWidget(meta)

    @property
    def template_id(self) -> str:
        return self._template_id

    def _build_thumbnail(self, thumbnail: Path) -> QFrame:
        frame = QFrame()
        frame.setObjectName("templateThumbFrame")
        frame.setFixedHeight(THUMBNAIL_HEIGHT)

        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(6, 6, 6, 6)
        frame_layout.addWidget(_ThumbnailLabel(QPixmap(str(thumbnail))))
        return frame

    def _build_preview(self, template: TemplateDefinition) -> QFrame:
        from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QWidget

        frame = QFrame()
        frame.setObjectName("templatePreview")

        grid = QGridLayout(frame)
        grid.setContentsMargins(10, 8, 10, 8)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(2)
        grid.setAlignment(Qt.AlignTop)

        categories = template.categories
        total = len(categories)
        mid = (total + 1) // 2  # Balanced split: left column gets ceil(total / 2)

        for index, col in enumerate(categories, start=1):
            lbl_text = _category_label(col)

            # Each item: a row widget with number label + text label for perfect alignment
            row_widget = QWidget()
            row_widget.setStyleSheet("background:transparent;")
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(4)

            num_label = QLabel(f"{index}.")
            num_label.setStyleSheet(
                "font-size:11.5px; font-weight:700; color:#3D5A80; "
                "border:none; background:transparent;"
            )
            num_label.setAlignment(Qt.AlignTop)

            text_label = QLabel(lbl_text)
            text_label.setWordWrap(True)
            text_label.setAlignment(Qt.AlignTop)
            text_label.setStyleSheet(
                "font-size:11.5px; color:#22303F; border:none; background:transparent;"
            )
            text_label.setSizePolicy(text_label.sizePolicy().horizontalPolicy(), QSizePolicy.Preferred)

            row_layout.addWidget(num_label, 0)
            row_layout.addWidget(text_label, 1)

            if index <= mid:
                row = index - 1
                col_idx = 0
            else:
                row = index - mid - 1
                col_idx = 1
            grid.addWidget(row_widget, row, col_idx)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        return frame

    def set_active(self, active: bool) -> None:
        if active == self._active:
            return
        self._active = active
        self.setObjectName("templateCardActive" if active else "templateCard")
        self._badge.setVisible(active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def mousePressEvent(self, event) -> None:
        self.selected.emit(self._template_id)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.preview_requested.emit(self._template_id)
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


class _CardsContainer(QWidget):
    """QWidget that keeps all TemplateCards at an equal height on resize."""

    def _cards(self) -> list[TemplateCard]:
        cards: list[TemplateCard] = []
        layout = self.layout()
        if layout is None:
            return cards
        for i in range(layout.count()):
            widget = layout.itemAt(i).widget()
            if isinstance(widget, TemplateCard):
                cards.append(widget)
        return cards

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        cards = self._cards()
        if not cards:
            return
        target = max(card.sizeHint().height() for card in cards)
        for card in cards:
            if card.height() != target:
                card.setFixedHeight(target)


class DashboardPage(QWidget):
    template_changed = Signal(str)
    import_template_requested = Signal()
    delete_template_requested = Signal(str)

    def __init__(
        self,
        employee_repository: EmployeeRepository,
        signer_repository: SignerRepository,
        holiday_repository: HolidayRepository,
        leave_repository: LeaveRepository,
        app_settings_repository: AppSettingsRepository,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)

        self.employee_repository = employee_repository
        self.signer_repository = signer_repository
        self.holiday_repository = holiday_repository
        self.leave_repository = leave_repository
        self.app_settings_repository = app_settings_repository
        self.template_registry = TemplateRegistry(app_settings_repository)
        self._thumbnail_attempted: set[str] = set()

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        outer_layout.addWidget(scroll_area)

        content = QWidget()
        layout = QVBoxLayout(content)

        layout.addWidget(
            PageHeader("Dashboard", "Aplikasi Pembuat Laporan Kegiatan Bulanan Farmasi")
        )

        layout.addWidget(self._create_guide_group())
        layout.addWidget(self._create_template_group())
        layout.addWidget(self._create_summary_group())
        layout.addLayout(self._create_shortcut_buttons())

        layout.addStretch()

        scroll_area.setWidget(content)

    def _create_guide_group(self) -> QGroupBox:
        group_box = QGroupBox("Langkah Penggunaan")

        layout = QVBoxLayout(group_box)
        for step in WORKFLOW_STEPS:
            label = QLabel(step)
            label.setWordWrap(True)
            layout.addWidget(label)

        return group_box

    def _create_template_group(self) -> QGroupBox:
        group_box = QGroupBox("Template Laporan")

        layout = QVBoxLayout(group_box)

        header_row = QHBoxLayout()
        self.template_caption = QLabel("Pilih template:")
        self.template_caption.setWordWrap(True)
        self.template_caption.setStyleSheet(
            "font-size:12px; font-weight:600; color:#3D5A80; border:none; background:transparent;"
        )
        header_row.addWidget(self.template_caption, 1)
        self.import_template_button = QPushButton("Impor Template…")
        self.import_template_button.setToolTip("Mengimpor template laporan .docx kustom")
        self.delete_template_button = QPushButton("Hapus Template")
        self.delete_template_button.setToolTip("Menghapus template impor beserta file .docx sumbernya")
        self.delete_template_button.setEnabled(False)
        header_row.addWidget(self.import_template_button)
        header_row.addWidget(self.delete_template_button)
        layout.addLayout(header_row)

        self._cards_container = _CardsContainer()
        self._cards_layout = QHBoxLayout(self._cards_container)
        self._cards_layout.setContentsMargins(0, 0, 0, 0)
        self._cards_layout.setSpacing(12)

        cards_scroll = QScrollArea()
        cards_scroll.setWidgetResizable(True)
        cards_scroll.setWidget(self._cards_container)
        cards_scroll.setFixedHeight(280)
        cards_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        cards_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        # Let the cards area shrink with the window (it scrolls horizontally
        # on its own) instead of forcing the whole Dashboard to scroll
        # sideways.
        cards_policy = cards_scroll.sizePolicy()
        cards_policy.setHorizontalPolicy(QSizePolicy.Ignored)
        cards_policy.setVerticalPolicy(QSizePolicy.Fixed)
        cards_scroll.setSizePolicy(cards_policy)
        layout.addWidget(cards_scroll)

        self.import_template_button.clicked.connect(self.import_template_requested.emit)
        self.delete_template_button.clicked.connect(self._request_delete_template)

        self._active_template_id: str = ""

        return group_box

    def _request_delete_template(self) -> None:
        if self._active_template_id:
            self.delete_template_requested.emit(self._active_template_id)

    def _thumbnail_hint(self) -> str:
        if libreoffice_available(self.app_settings_repository):
            return THUMBNAIL_HINT_GENERIC
        return THUMBNAIL_HINT_WITHOUT_LIBREOFFICE

    def _build_template_cards(self, active_id: str) -> None:
        self._active_template_id = active_id
        while self._cards_layout.count():
            item = self._cards_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        hint = self._thumbnail_hint()
        card_count = 0
        for template in self.template_registry.all():
            path = thumbnail_path(template)
            thumbnail = path if path.exists() else None
            card = TemplateCard(
                template,
                active=template.id == active_id,
                thumbnail=thumbnail,
                thumbnail_hint="" if thumbnail else hint,
            )
            card.selected.connect(self._on_template_changed)
            card.preview_requested.connect(self._open_template_preview)
            self._cards_layout.addWidget(card)
            card_count += 1
        self._cards_layout.addStretch()

        # Keep cards at their minimum width and let the cards area scroll
        # horizontally on small windows instead of squeezing them.
        if card_count:
            min_width = card_count * 250 + (card_count - 1) * self._cards_layout.spacing()
            self._cards_container.setMinimumWidth(min_width)

        self._update_delete_button_state()

    def _update_delete_button_state(self) -> None:
        self.delete_template_button.setEnabled(
            self._active_template_id is not None and self._active_template_id.startswith("imported_")
        )

    def _on_template_changed(self, template_id: str) -> None:
        if not template_id:
            return
        self._active_template_id = template_id
        self.template_changed.emit(template_id)
        self._update_delete_button_state()
        for card in self._cards_container._cards():
            card.set_active(card.template_id == template_id)

    def _open_template_preview(self, template_id: str) -> None:
        template = self.template_registry.get(template_id)
        if template is None:
            return

        path = thumbnail_path(template)
        if not path.exists():
            path = self._ensure_thumbnail_with_progress(template) or path

        if path.exists():
            TemplatePreviewDialog(template, path, self).exec()
            return

        QMessageBox.information(
            self,
            "Pratinjau Tidak Tersedia",
            "Gambar pratinjau template belum tersedia.\n\n"
            "Pasang LibreOffice agar aplikasi dapat membuat pratinjau dari file .docx.",
        )

    def _ensure_thumbnail_with_progress(self, template: TemplateDefinition) -> Path | None:
        if not libreoffice_available(self.app_settings_repository):
            return None

        progress = QProgressDialog(
            f'Membuat pratinjau "{template.name}"…',
            None,
            0,
            0,
            self,
        )
        progress.setWindowTitle("Membuat Pratinjau Template")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setCancelButton(None)
        progress.show()
        QApplication.processEvents()
        try:
            return ensure_thumbnail(template, self.app_settings_repository)
        finally:
            progress.close()

    def _ensure_missing_thumbnails(self) -> None:
        if not self.isVisible():
            return

        missing = [
            template
            for template in self.template_registry.all()
            if not thumbnail_path(template).exists() and template.id not in self._thumbnail_attempted
        ]
        if not missing:
            return

        active_id = self._active_template_id or self.template_registry.get_active().id
        if not libreoffice_available(self.app_settings_repository):
            self._thumbnail_attempted.update(template.id for template in missing)
            self._build_template_cards(active_id)
            return

        progress = QProgressDialog(
            "Membuat pratinjau template…",
            "Batal",
            0,
            len(missing),
            self,
        )
        progress.setWindowTitle("Membuat Pratinjau Template")
        progress.setWindowModality(Qt.WindowModal)
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.show()

        generated = False
        try:
            for index, template in enumerate(missing):
                if progress.wasCanceled():
                    break
                progress.setValue(index)
                progress.setLabelText(f'Membuat pratinjau "{template.name}"…')
                QApplication.processEvents()
                self._thumbnail_attempted.add(template.id)
                if ensure_thumbnail(template, self.app_settings_repository):
                    generated = True
            progress.setValue(len(missing))
        finally:
            progress.close()

        if generated:
            self._build_template_cards(active_id)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        QTimer.singleShot(0, self._ensure_missing_thumbnails)

    def _create_summary_group(self) -> QGroupBox:
        group_box = QGroupBox("Ringkasan Data")

        form_layout = QFormLayout(group_box)

        self.employee_count_label = QLabel("-")
        self.signer_count_label = QLabel("-")
        self.holiday_count_label = QLabel("-")
        self.leave_count_label = QLabel("-")

        form_layout.addRow(QLabel("Jumlah Pegawai Terdaftar"), self.employee_count_label)
        form_layout.addRow(QLabel("Jumlah Penandatangan Terdaftar"), self.signer_count_label)
        form_layout.addRow(QLabel("Jumlah Hari Libur Tersimpan"), self.holiday_count_label)
        form_layout.addRow(QLabel("Jumlah Data Cuti Tersimpan"), self.leave_count_label)

        return group_box

    def _create_shortcut_buttons(self) -> QHBoxLayout:
        buttons_layout = QHBoxLayout()

        self.go_settings_button = QPushButton("Buka Pengaturan")
        self.go_input_button = QPushButton("Buka Data Laporan")

        buttons_layout.addWidget(self.go_settings_button)
        buttons_layout.addWidget(self.go_input_button)
        buttons_layout.addStretch()

        return buttons_layout

    def refresh_summary(self) -> None:
        self._build_template_cards(self.template_registry.get_active().id)
        self.employee_count_label.setText(str(len(self.employee_repository.get_all())))
        self.signer_count_label.setText(str(len(self.signer_repository.get_all())))
        self.holiday_count_label.setText(str(len(self.holiday_repository.get_all())))
        self.leave_count_label.setText(str(len(self.leave_repository.get_all())))
